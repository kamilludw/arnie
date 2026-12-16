"""Explicitly verify one reviewed revision on Apple silicon. No listener or PR polling."""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess as sp
import sys
import tempfile
from pathlib import Path

from release import version, notes, validate_history

REPO = "kludw/arnie"
OWNER_ID = 75494799
STEPS = ("verify", "sanitize", "replay", "performance")
PREFIX = "arnie/mac/"


def supported(system, arch):
    return (system, arch) == ("Darwin", "arm64")


def authorize(sha, main, statuses):
    if main != sha:
        raise ValueError("main moved or candidate has not been promoted")
    latest = {}
    for row in statuses:  # GitHub returns statuses newest first
        latest.setdefault(row["context"], row)
    for step in STEPS:
        r = latest.get(PREFIX+step, {})
        if (r.get("sha") != sha or r.get("state") != "success"
                or r.get("creator", {}).get("id") != OWNER_ID):
            raise ValueError("missing trusted success for "+step)


def validate_report(sha, report):
    if (report.get("commit") != sha or not supported(report.get("system"),report.get("arch"))
            or not all(report.get("reports",{}).get(k,{}).get("timings",{}).get("runtime")
                       for k in ("candidate","baseline"))):
        raise ValueError("benchmark evidence does not match the candidate")


def api(endpoint, *args):
    return json.loads(sp.check_output(["gh","api","repos/"+REPO+"/"+endpoint,*args],timeout=60))


def post(sha, step, state, message):
    print(step, state, message, flush=True)
    api("statuses/"+sha,"-f","state="+state,"-f","context="+PREFIX+step,
        "-f","description="+message[:140])


def check(sha, evidence):
    # Only the coordinator selects the revision. Never run arbitrary PR references.
    env = {k:os.environ[k] for k in ("PATH","HOME","TMPDIR","LANG","DEVELOPER_DIR","SDKROOT") if k in os.environ}
    env["CC"] = "clang"
    with tempfile.TemporaryDirectory(prefix="arnie-mac-") as tmp:
        folder = Path(tmp)/"candidate"
        ref = Path(tmp)/"reference"

        def run(*args, cwd=folder):
            sp.run(args,cwd=cwd,env=env,check=True,timeout=1200)

        run("git","clone","--quiet","--no-local","--no-checkout",str(Path.cwd()),str(folder),cwd=tmp)
        run("git","checkout","--quiet","--detach",sha)
        tags = sp.check_output(["git","tag","--merged",sha],cwd=folder,text=True).splitlines()
        base = max((t for t in tags if re.fullmatch(r"v\d+\.\d+\.\d+",t)),key=lambda t: version(t[1:]))
        for step in STEPS:
            post(sha,step,"pending","Awaiting local macOS ARM64 check")
        for step in STEPS:
            try:
                post(sha,step,"pending","Running on macOS ARM64")
                message = "Passed on macOS ARM64"
                if step == "verify":
                    run("make","verify")
                elif step == "sanitize":
                    run("make","sanitize")
                elif step == "replay":
                    run("make")
                    run(sys.executable,"-B","tools/release.py","--gate")
                else:
                    ref.mkdir()
                    tar = sp.check_output(["git","archive",base],cwd=folder)
                    sp.run(["tar","-xf","-","-C",ref],input=tar,check=True)
                    run("make",cwd=ref)
                    run("make","bench","BASELINE="+str(ref/"build/arnie"))
                    report = folder/"build/performance.json"
                    data = json.loads(report.read_text())
                    validate_report(sha,data)
                    evidence.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(report,evidence)
                    message = f"Compared to {base}, {len(data['warnings'])} timing flags"
                post(sha,step,"success",message)
            except BaseException:
                post(sha,step,"failure","Local Mac verification failed")
                for pending in STEPS[STEPS.index(step)+1:]:
                    post(sha,pending,"error","Blocked by "+step)
                raise
    print("Review",evidence,"before promoting.")


def publish(sha, evidence):
    report = json.loads(evidence.read_text())
    validate_report(sha,report)
    statuses = api("commits/"+sha+"/statuses?per_page=100")
    for s in statuses:
        s.setdefault("sha",sha)
    authorize(sha,api("git/ref/heads/main")["object"]["sha"],statuses)
    raw = Path("VERSION").read_text()
    version(raw)
    number = raw.strip()
    history = Path("docs/history.md").read_text()
    validate_history(history,number)
    tag = "v"+number
    if api("git/matching-refs/tags/"+tag) and any(
            r["ref"]=="refs/tags/"+tag for r in api("git/matching-refs/tags/"+tag)):
        if api("commits/"+tag)["sha"] != sha:
            raise ValueError("existing tag points at a different revision")
        if sp.run(["gh","release","view",tag,"--repo",REPO],stdout=sp.DEVNULL).returncode == 0:
            print("Already published",tag)
            return
    sp.run(["gh","release","create",tag,"--repo",REPO,"--target",sha,
            "--title","Arnie "+tag,"--notes",notes(history,number),str(evidence)],check=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action",choices=("verify","publish"))
    p.add_argument("sha")
    args = p.parse_args()
    sha = args.sha
    if not supported(platform.system(),platform.machine()):
        p.error("local release checks require native macOS ARM64")
    if not re.fullmatch("[0-9a-f]{40}",sha) or sp.check_output(["git","rev-parse","HEAD"],text=True).strip()!=sha:
        p.error("supply the full reviewed commit at HEAD")
    if sp.check_output(["git","status","--porcelain"]).strip():
        p.error("use a clean checkout")
    if int(sp.check_output(["gh","api","user","--jq",".id"])) != OWNER_ID:
        p.error("maintainer account required")
    if api("commits/"+sha)["sha"]!=sha:
        p.error("revision is not on GitHub")
    evidence = Path("build")/("performance-"+sha+".json")
    if args.action=="verify":
        check(sha,evidence)
    else:
        publish(sha,evidence)


if __name__=="__main__":
    main()

"""Link both reviewed Arnie grammars into one opt-in executable."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import target

ROOT = target.ROOT


def build(output, choices):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"output already exists: {output}")
    subprocess.run(["python3", "-B", "tools/seed.py", "build/arnie"], cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "src"
        work.mkdir()
        upper = work / "uppercase"
        upper.mkdir()
        target.prepare(work)
        target.self_host(work, upper, choices)

        # Keep each private driver ABI, observer and module inventory local
        # to its own grammar. Both hosts use the original independent source.
        native = ROOT / "src/native.h"
        symbols = re.findall(r"\bX\((driver\w+)\)", native.read_text())
        symbols.extend(["arnie_driver", "arnie_tokens", "arnie_tokens_observe"])
        aliases = work / "legacy.h"
        aliases.write_text("".join(f"#define {s} legacy_{s}\n" for s in symbols))
        legacy = ["-include", aliases]
        objects = [work / "scanner.o", work / "driver.o"]
        cc = ["cc", "-std=c17", "-iquote", ROOT / "src"]

        def compile_unit(source, entry, flags):
            obj = work / (entry + ".o")
            subprocess.run([*cc, *flags, "-Dmain=" + entry, "-c", source, "-o", obj], check=True)
            objects.append(obj)

        for unit, entry, flags in (("scanner", "legacy_arnie_tokens", []),
                                   ("driver", "legacy_arnie_driver", ["-include", native])):
            source = ROOT / "seed" / (unit + ".c")
            if source.read_bytes() != (ROOT / "build/stage" / source.name).read_bytes():
                raise ValueError(f"stale {unit} seed")
            compile_unit(source, entry, [*legacy, *flags])
        compile_unit(ROOT / "src/independent.c", "legacy_main", legacy)
        # cache_io.h reads ../build/version.inc for both the shared key and
        # the manifest's toolchain field. Scope this identity to the staged
        # uppercase host. Legacy retains the exact default compiler identity.
        version = (ROOT / "VERSION").read_text().strip() + "+names.uppercase"
        metadata = work.parent / "build"
        metadata.mkdir()
        (metadata / "version.inc").write_text("#define ARNIE_VERSION " + json.dumps(version) + "\n")
        shutil.copyfile(ROOT / "src/cache_io.h", work / "cache_io.h")
        compile_unit(work / "independent.c", "uppercase_main", [])
        exe = work / "dual"
        subprocess.run([*cc, ROOT / "tools/target/dual.c", *objects, "-o", exe], check=True)
        for unit, command in (("scanner", "emit-c"), ("driver", "driver-c")):
            for mode, sources, reference in (("legacy", ROOT / "src", ROOT / "seed"),
                                             ("uppercase", upper, upper)):
                got = subprocess.check_output([exe, "--names=" + mode, command, sources / (unit + ".arn")])
                if got != (reference / (unit + ".c")).read_bytes():
                    raise ValueError(f"{mode} {unit} translation did not reproduce")
        with output.open("xb") as out, exe.open("rb") as src:
            shutil.copyfileobj(src, out)
        output.chmod(0o755)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", required=True, type=Path, help="new executable")
    parser.add_argument("--choices", required=True, type=Path, help="reviewed scanner choices")
    args = parser.parse_args()
    try:
        build(args.o, args.choices)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"{exc}\n")

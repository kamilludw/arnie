"""Provenance for the two disposable uppercase translations."""
import json
from pathlib import Path

import target_snapshot as snapshot

HASHES = {
    "scanner.c": "c4939fccb4317d174ecbb09b3e2ec167595589d7fd7aa68aa87599cdbd3c6f97",
    "driver.c": "43700638772ba9a76d488a9f4477203a42ad0fdeeaba32706b1756af9480fc25",
}


def manifest():
    try:
        review = snapshot.review()
        snapshot.inventory(Path("src"), review["sources"])
        snapshot.inventory(Path("seed"), HASHES)
        version = Path("VERSION").read_bytes()
        if version != b"0.24.0+names.uppercase\n":
            raise ValueError("unexpected generator")
        paths = {p.relative_to("src").as_posix() for p in Path("src").rglob("*.arn")}
        if paths != set(review["sources"]):
            raise ValueError("unreviewed sources")
    except (ValueError, OSError) as exc:
        raise SystemExit("seed manifest mismatch: " + str(exc)) from exc
    data = {
        "generator": version.decode().strip(),
        "generation": "tools/target.py --self-host, reviewed uppercase grammar",
        "review_sha256": snapshot.REVIEW_SHA256,
        "source_sha256": review["sources"],
        "translations": len(HASHES),
        "target": "macOS ARM64, C17, POSIX",
        "sha256": HASHES,
    }
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    print(manifest(), end="")

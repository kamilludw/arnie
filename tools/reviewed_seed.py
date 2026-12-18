"""Provenance for the two disposable uppercase translations."""
import json
from pathlib import Path

import target_snapshot as snapshot

LEGACY_MANIFEST = "f524f379bcb58fb87086549d372aa8d31ca3c1a61925d37371a5513bc09298a6"
HASHES = {
    "scanner.c": "c4939fccb4317d174ecbb09b3e2ec167595589d7fd7aa68aa87599cdbd3c6f97",
    "driver.c": "43700638772ba9a76d488a9f4477203a42ad0fdeeaba32706b1756af9480fc25",
}


def legacy_sources(review):
    return {name: digest for name, digest in review["export"].items()
            if name.startswith("src/") and name.endswith(".arn")}


def verify_legacy(review):
    folder = Path("seed/legacy")
    data = snapshot.checked(folder / "manifest.json", LEGACY_MANIFEST)
    snapshot.inventory(folder, json.loads(data)["sha256"])
    snapshot.inventory(Path("legacy"), legacy_sources(review))
    snapshot.checked(Path("legacy/VERSION"), review["recovery"]["VERSION"])


def manifest():
    try:
        review = snapshot.review()
        verify_legacy(review)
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
        "legacy_manifest_sha256": LEGACY_MANIFEST,
        "review_sha256": snapshot.REVIEW_SHA256,
        "source_sha256": review["sources"],
        "translations": len(HASHES),
        "target": "macOS ARM64, C17, POSIX",
        "sha256": HASHES,
    }
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


if __name__ == "__main__":
    print(manifest(), end="")

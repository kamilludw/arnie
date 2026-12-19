"""Provenance for the checked-in uppercase translations."""
import json
import sys
from pathlib import Path

import target_snapshot as snapshot

LEGACY_MANIFEST = "f524f379bcb58fb87086549d372aa8d31ca3c1a61925d37371a5513bc09298a6"
HASHES = {
    "scanner.c": "67b0c75af46ae9e041a690b29a4b5b7cdf105bfce0cc28991f8c507b8df40d7d",
    "driver.c": "55edff89e577ab7629ab17a9fdc5f77863798b7335cf7c456d283549e0303acd",
}


def legacy_sources(review):
    return {name: digest for name, digest in review["export"].items()
            if name.startswith("src/") and name.endswith(".arn")}


def verify_legacy(review):
    folder = Path("seed/legacy")
    data = snapshot.checked(folder / "manifest.json", LEGACY_MANIFEST)
    snapshot.inventory(folder, json.loads(data)["sha256"])
    verify_legacy_sources(review)


def verify_legacy_sources(review):
    expected = legacy_sources(review)
    snapshot.inventory(Path("tools/legacy"), expected)
    actual = {p.relative_to("tools/legacy").as_posix() for p in Path("tools/legacy/src").rglob("*.arn")}
    if actual != set(expected):
        raise ValueError("unreviewed legacy sources")
    snapshot.checked(Path("tools/legacy/VERSION"), review["recovery"]["VERSION"])


def manifest():
    try:
        review = snapshot.review()
        verify_legacy(review)
        snapshot.inventory(Path("src"), review["sources"])
        snapshot.inventory(Path("seed"), HASHES)
        version = Path("tools/legacy/VERSION").read_bytes().removesuffix(b"\n") + b"+names.uppercase\n"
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
    if sys.argv[1:] == ["--legacy-sources"]:
        try:
            verify_legacy_sources(snapshot.review())
        except (ValueError, OSError) as exc:
            raise SystemExit(str(exc)) from exc
    elif len(sys.argv) == 1:
        print(manifest(), end="")
    else:
        raise SystemExit("usage: reviewed_seed.py [--legacy-sources]")

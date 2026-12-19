"""Provenance for the checked-in uppercase translations."""
import json
import sys
from pathlib import Path

import target_snapshot as snapshot

LEGACY_MANIFEST = "f524f379bcb58fb87086549d372aa8d31ca3c1a61925d37371a5513bc09298a6"
HASHES = {
    "scanner.c": "8fdf8cc25dc45e7527c252b1690210d6de67071728345d9a85cb7e7923dbfd5e",
    "driver.c": "6800968d1ce7b4cc3000f2b8d258bae7660632508b58a90ee4b9c0ffb54e2670",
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

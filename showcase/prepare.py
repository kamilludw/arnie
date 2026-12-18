"""Fetch immutable reference inputs and extract ordinary files only."""
import base64
import hashlib
import io
from pathlib import Path
import shutil
import tarfile
from urllib.request import urlopen

PACKAGES = {
    "ms": ("2.1.3", "6FlzubTLZG3J2a/NVCAleEhjzq5oxgHyaCU9yYXvcLsvoVaHJq/s5xXI6/XXP6tz7R9xAOtHnSO/tXtF3WRTlA==", "license.md"),
    "semver": ("7.7.3", "SdsKMrI9TdgjdweUSR9MweHA4EJ8YxHn8DFaDisvhVlUOe4BF1tLD7GAj0lIqWVl+dPb/rExr0Btby5loQm20Q==", "LICENSE"),
    "escape-string-regexp": ("5.0.0", "/veY75JbMK4j1yjvuUxuVsiS/hr/4iHs9FTT6cgTexxdE0Ly/glccBAkloH/DofkjRbZU3bnoj38mOmhkZ0lHw==", "license"),
}
root = Path(__file__).resolve().parents[1]
for name, (version, expected, license_name) in PACKAGES.items():
    directory = root / "build/reference" / name
    with urlopen(f"https://registry.npmjs.org/{name}/-/{name}-{version}.tgz", timeout=30) as response:
        data = response.read()
    if hashlib.sha512(data).digest() != base64.b64decode(expected):
        raise ValueError(f"Unexpected package contents for {name}")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive:
            rel = Path(member.name).relative_to("package")
            if not member.isfile() or ".." in rel.parts:
                raise ValueError(member.name)
            path = directory / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as source, path.open("wb") as output:
                shutil.copyfileobj(source, output)
    if (directory / license_name).read_bytes() != (root / f"showcase/notices/{name}.txt").read_bytes():
        raise ValueError(f"License notice mismatch for {name}")

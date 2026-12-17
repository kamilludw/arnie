"""Bundle the independent host and its local headers for a standalone link."""
from pathlib import Path
import re


def expand(path):
    return re.sub(r'^#include "([^"]+)"$', lambda m: expand(path.parent / m[1]),
                  path.read_text(), flags=re.M)


print(*expand(Path("src/independent.c")).encode(), sep=",")

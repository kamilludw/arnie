"""Apply reviewed naming changes to the complete language specification."""
import re

# Each edit names a unique passage so unrelated prose, including legacy examples,
# diagnostics and literal strings, cannot be silently rewritten.
EDITS = (
    ("Use lowerCamelCase for locals, fields and functions, PascalCase for types and variants, "
     "lowercase for modules and UPPER_SNAKE_CASE for constants.",
     "Use the same uppercase ASCII spelling for every user-defined identifier, including module components."),
    ("A local name starts with a lowercase ASCII letter and contains at most 63 ASCII letters and digits. "
     "Reserved words used as binding targets produce E004 at the end of the word.",
     "A name starts with an uppercase ASCII letter. Use uppercase letters, digits and single underscores "
     "between groups, up to 63 bytes. A malformed or reserved binding target produces E004 over its source bytes."),
    ("## Proposed naming migration", "## Identifier spelling and migration"),
    ("The opt-in tool `tools/naming.py` checks an ASCII target spelling against", "Each user identifier must match"),
    ("The running grammar stays unchanged.", "Use `--names=legacy` to select the earlier grammar explicitly."),
    ("The proposed rule covers", "This rule covers"),
    ("Only the disposable `tools/rehearse.py` link selects uppercase",
     "The assembled compiler selects uppercase"),
    ("Dot-separated components use lowercase letters and optional trailing digits or further lowercase letters, "
     "obey the 63-byte name bound and exclude reserved names, list and map.",
     "Each dot-separated component uses the uppercase identifier grammar with a 63-byte limit. "
     "Match directory entries exactly, including case."),
    ("distinct PascalCase variant", "distinct uppercase variant"),
    ("`Type.Variant` for a unit value and `Type.Variant(value)`", "`TYPE.VARIANT` for a unit value and `TYPE.VARIANT(VALUE)`"),
    ("a PascalCase nominal interface", "an uppercase nominal interface"),
)


def stage(source, target):
    text = source.read_text()
    for before, after in EDITS:
        if text.count(before) != 1:
            raise ValueError(f"review specification passage: {before}")
        text = text.replace(before, after)
    target.write_text(text)
    result = target.read_text()
    match = re.search(r"^Each user identifier must match `([^`]+)` with a (\d+)-byte limit\.", result, re.M)
    if not match or result != text or any(word in result for word in ("lowerCamelCase", "PascalCase")):
        raise ValueError("stale assembled specification")
    return dict(identifier=match[1], limit=int(match[2]), headings=re.findall(r"^#+ .*", result, re.M),
                bytes=target.stat().st_size)

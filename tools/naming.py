"""Read-only SCREAMING_SNAKE_CASE migration for checked Arnie projects."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
KEYWORDS = {row["keyword"] for row in json.loads((ROOT / "docs/keywords.json").read_text())}
TARGET = re.compile(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*")
HOST = set("ioArgument ioRead ioWrite ioStdout ioStderr ioStatus ioReader ioWriter "
           "ioReadChunk ioWriteChunk ioClose".split())
BUILTINS = {"bytes", "string", "float", "int", "list", "map", "IoError"}
IO_VARIANTS = set("Argument Encoding Path Open Read Write".split())


def violation(name):
    if name in KEYWORDS:
        return "reserved"
    if len(name) > 63:
        return "length"
    if not TARGET.fullmatch(name):
        return "syntax"


def spelling(name):
    if TARGET.fullmatch(name):
        return name
    # Preserve existing groups and split an acronym before a capitalized word.
    name = re.sub(r"([A-Z])([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).upper()


@dataclass(frozen=True)
class Token:
    kind: str
    start: int
    end: int
    text: str


def expressions(data, start):
    """Find outer interpolation ranges. Nested strings are scanned separately."""
    spans = []
    i = start + 1
    depth = 0
    while i < len(data):
        ch = data[i]
        if ch == 92:
            i += 2
            continue
        if ch == 34:
            if not depth:
                return i + 1, spans
            i, _ = expressions(data, i)
            continue
        if ch == 123:
            if not depth:
                begin = i + 1
            depth += 1
        if ch == 125:
            depth -= 1
            if not depth:
                spans.append((begin, i))
        i += 1
    raise ValueError("unterminated string")


def location(raw):
    file_id, offset = raw.split(":")
    return int(file_id), int(offset)


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate choice key {key}")
        result[key] = value
    return result


class Project:
    def __init__(self, source, compiler, driver=False, choices=None):
        self.source = source.absolute()
        self.root = self.source if source.is_dir() else self.source.parent
        self.compiler = compiler
        self.driver = driver
        self.choice_file = choices
        self.choices = {}
        self.applied = set()
        self.external = set()
        self.units = {}
        self.links = {}
        self.defs = {}
        self.groups = defaultdict(list)
        self.members = defaultdict(list)
        self.member_uses = []
        self.constants = {}
        self.receivers = {}
        self.contracts = {}
        self.matches = {}
        self.types = {}
        self.import_targets = {}
        self.uses_io = False
        self.issues = []
        self.imports = {}
        self.edits = defaultdict(dict)

    def query(self, action, source):
        result = subprocess.run([self.compiler, action, source], capture_output=True)
        if result.returncode:
            raise ValueError(result.stderr.decode(errors="replace").strip() or f"{action} failed")
        return result.stdout.decode()

    def private_listing(self, stage):
        # check-driver owns signatures, effects, visibility and diagnostics.
        # Public resolve has no ABI table. Append lexical declarations only
        # in scratch copies. Existing byte offsets stay identical.
        header = (ROOT / "src/native.h").read_text().replace(chr(92) + "\n", "")
        abi = {}
        for group, args in [("DRIVER_CALLS", ""), ("DRIVER_INDEXED", "_: int")]:
            macro = re.search(r"^#define " + group + r"\(X\) (.+)$", header, re.M)
            if not macro:
                raise ValueError("missing driver ABI table")
            for name in re.findall(r"X\((\w+)\)", macro[1]):
                abi[name] = args
        pending = [self.source]
        done = set()
        while pending:
            module = pending.pop()
            if module in done:
                continue
            done.add(module)
            paths = sorted(module.glob("*.arn")) if module.is_dir() else [module]
            if not paths:
                raise ValueError(f"empty module {module}")
            calls = set()
            declared = set()
            for path in paths:
                rel = path.relative_to(self.root)
                if path.resolve() != self.root.resolve() / rel or ".." in rel.parts:
                    raise ValueError(f"unsafe project path {path}")
                data = path.read_bytes()
                copy = stage / rel
                copy.parent.mkdir(parents=True, exist_ok=True)
                copy.write_bytes(data)
                for scope, line in self.lines(path, data):
                    if line[0].text == "I HAVE DETAILED FILES":
                        pending.append(self.root.joinpath(*(t.text for t in line if t.kind == "NAME")))
                    initializer = any((f, tok.start) in self.constants for tok in line[:3])
                    for seq in self.sequences(line, data, stage.parent / "expression.arn"):
                        for i, tok in enumerate(seq[:-1]):
                            if tok.text not in abi or seq[i+1].text != "(":
                                continue
                            prev = seq[i-1].text if i else ""
                            if prev == "LEARN IT WELL":
                                if not scope:
                                    declared.add(tok.text)
                            elif prev != ".":
                                calls.add(tok.text)
            with copy.open("ab") as stream:
                for name in sorted(calls - declared):
                    args = abi[name]
                    stream.write(f"\nDO IT LEARN IT WELL {name}({args}) int\n    TAKE IT BACK 0\n".encode())
        self.read_listing(stage, abi)

    def read_listing(self, stage, abi):
        synthetic = set()
        source = stage / self.source.relative_to(self.root)
        for row in self.query("resolve", source).splitlines():
            kind, loc, word, detail = row.split(" ", 3)
            if kind == "file":
                rel = Path(detail).relative_to(stage)
                path = self.root / rel
                if ".." in rel.parts or path.resolve() != self.root.resolve() / rel:
                    raise ValueError(f"unsafe project path {path}")
                self.units[int(loc)] = (word, rel, path.read_bytes())
            elif kind == "ref":
                self.links[location(loc)] = (word, location(detail))
            else:
                f, pos = location(loc)
                if pos >= len(self.units[f][2]):
                    if kind != "function" or word not in abi:
                        raise ValueError("unexpected lexical declaration")
                    synthetic.add((f, pos))
                self.defs[f, pos] = (kind, word)
                if kind == "import":
                    self.import_targets[f, pos] = detail
                if kind in {"record", "enum", "interface"}:
                    self.types[f, pos] = (f, pos)
        if not self.units:
            raise ValueError("compiler provided no project graph")
        for loc, (word, dest) in self.links.items():
            if dest not in self.defs or self.defs[dest][1] != word:
                raise ValueError(f"unresolved reference to {word}")
            if dest in synthetic:
                self.external.add(loc)
        for loc in self.external:
            del self.links[loc]
        for loc in synthetic:
            del self.defs[loc]

    def resolve(self):
        if self.driver:
            self.query("check-driver", self.source)
            with tempfile.TemporaryDirectory() as tmp:
                stage = Path(tmp) / "project"
                stage.mkdir()
                self.private_listing(stage)
        else:
            self.query("check", self.source)
            self.read_listing(self.root, {})

    def tokens(self, path, data, base=0):
        for row in self.query("tokens", path).splitlines():
            kind, start, end = row.split()
            lo, hi = base + int(start), base + int(end)
            if kind not in {"SPACE", "COMMENT", "BREAK"}:
                yield Token(kind, lo, hi, data[lo:hi].decode())

    def lines(self, path, data):
        stack, line = [], []
        for tok in self.tokens(path, data):
            if tok.kind == "INDENT":
                stack.append(header)
            elif tok.kind == "DEDENT":
                stack.pop()
            elif tok.kind in {"NL", "EOF"}:
                if line:
                    yield tuple(stack), line
                    header = line[0].start
                    line = []
            else:
                line.append(tok)

    def site(self, file_id, tok):
        return dict(path=str(self.units[file_id][1]), start=tok.start, end=tok.end, name=tok.text)

    def load_choices(self):
        if self.choice_file is None:
            return
        rows = json.loads(self.choice_file.read_bytes(), object_pairs_hook=unique_keys)
        if not isinstance(rows, list):
            raise ValueError("expected a list of declaration choices")
        files = {str(path): f for f, (_, path, _) in self.units.items()}
        hashes = {f: hashlib.sha256(data).hexdigest() for f, (_, _, data) in self.units.items()}
        strings = {"path", "name", "target", "sha256"}
        for index, row in enumerate(rows, 1):
            if (not isinstance(row, dict) or set(row) != strings | {"start", "end"}
                    or any(not isinstance(row[k], str) for k in strings)
                    or any(type(row[k]) is not int for k in ("start", "end"))):
                raise ValueError(f"invalid declaration choice {index}")
            path, start, end = row["path"], row["start"], row["end"]
            label = f"{path} at bytes {start}..{end}"
            f = files.get(path)
            if f is None or row["sha256"] != hashes[f]:
                raise ValueError(f"unknown or stale file for {label}")
            data = self.units[f][2]
            if not 0 <= start < end <= len(data) or data[start:end] != row["name"].encode():
                raise ValueError(f"stale declaration span for {label}")
            if (f, start) in self.choices:
                raise ValueError(f"duplicate choice for {label}")
            if violation(row["target"]):
                raise ValueError(f"invalid target spelling for {label}")
            self.choices[f, start] = row

    def edit(self, f, tok, definition=None):
        key = definition if definition is not None else self.target(f, tok)
        row = self.choices.get(key)
        self.edits[f][tok.start] = (tok.end, row["target"] if row else spelling(tok.text))

    def declare(self, f, tok, namespace, scope):
        site = self.site(f, tok)
        key = (f, tok.start)
        row = self.choices.get(key)
        if row is not None:
            if row["name"] != tok.text or row["end"] != tok.end:
                raise ValueError(f"incomplete declaration span at {site}")
            if key in self.import_targets:
                raise ValueError(f"module moves require a separate review at {site}")
            self.applied.add(key)
        target = row["target"] if row else spelling(tok.text)
        problem = violation(target)
        if problem:
            self.issues.append(dict(code=problem, target=target, sites=[site]))
        group = self.groups[namespace, target]
        for other, prior in group:
            # A checked source can already distinguish identical spellings
            # (explicit interface dispatch). Only new aliases are conflicts.
            if prior["name"] == tok.text:
                continue
            # Walk in lexical order. Earlier child scopes have expired by
            # the time a binding in their parent appears. Globals span files.
            if not scope or scope[:len(other)] == other:
                self.issues.append(dict(code="collision", target=target, sites=[prior, site]))
        group.append((scope, site))
        self.edit(f, tok)

    def declarations(self, f, module, lines):
        nodes = {}
        owners = {}
        interfaces = {}
        for path, line in lines:
            first = line[0].start
            words = [t.text for t in line]
            names = [t for t in line if t.kind == "NAME"]
            nodes[first] = words
            if any(t.text in HOST | {"IoError"} and (f, t.start) not in self.links for t in names):
                self.uses_io = True
            if not path and names:
                if words[0] == "YOU ARE JOHN CONNOR":
                    # Implementations of different interfaces still share the
                    # receiver's method namespace, even across file boundaries.
                    receiver = self.links.get((f, names[-1].start))
                    if not receiver:
                        raise ValueError("unresolved implementation receiver")
                    owners[first] = receiver[1]
                    self.receivers[f, first] = receiver[1]
                    iface = line[words.index("for")-1]
                    interfaces[first] = self.target(f, iface)
                else:
                    owners[first] = (f, names[0].start)
            parent = nodes[path[-1]] if path else []
            method = bool(path) and "LEARN IT WELL" in words
            if method or "WHAT'S IN THIS" in parent or "WHAT THE HELL ARE YOU" in parent:
                tok = names[0]
                kind = "method" if method else ("field" if "WHAT'S IN THIS" in parent else "variant")
                self.members[tok.text].append((kind, owners[path[-1]], (f, tok.start), self.site(f, tok)))
                if method and path[-1] in interfaces:
                    self.contracts[f, tok.start] = (interfaces[path[-1]], tok.text)
                self.declare(f, tok, ("member", owners[path[-1]]), ())
            if words[0] == "I HAVE DETAILED FILES":
                directory = Path()
                for tok in names:
                    directory /= tok.text
                    self.imports[directory] = self.site(f, tok)
                    self.edit(f, tok)
                    if tok != names[-1] and violation(spelling(tok.text)):
                        self.issues.append(dict(code=violation(spelling(tok.text)),
                                                target=spelling(tok.text), sites=[self.site(f, tok)]))
            for tok in names:
                loc = (f, tok.start)
                if loc not in self.defs:
                    continue
                kind, name = self.defs[loc]
                if name != tok.text:
                    raise ValueError(f"definition span mismatch for {name}")
                scope = ()
                if kind in {"param", "local"}:
                    scope = (f,) + path
                    if kind == "param" or words[0] == "REPEAT" or "HOW DO I LOOK" in parent:
                        scope += (first,)
                self.declare(f, tok, ("module", module), scope)
                if kind == "constant":
                    self.constants[loc] = dict(definition=self.site(f, tok),
                                               target=self.edits[f][tok.start][1], uses=[])

    def sequences(self, tokens, data, scratch):
        yield tokens
        for tok in tokens:
            if tok.kind == "STRING":
                for start, end in expressions(data, tok.start)[1]:
                    scratch.write_bytes(data[start:end])
                    inner = list(self.tokens(scratch, data, start))
                    yield from self.sequences(inner, data, scratch)

    def target(self, f, tok):
        loc = (f, tok.start)
        return self.links.get(loc, (None, loc))[1]

    def nominal(self, f, tokens):
        if not tokens:
            return None
        # A list or map carries its element owner through indexing and loops.
        if tokens[0].text == "[":
            return self.nominal(f, tokens[1:])
        if tokens[0].text == "{" and len(tokens) > 2 and tokens[2].text == ":":
            return self.nominal(f, tokens[3:])
        if tokens[0].text == "IoError":
            return "IoError"
        pos = 0
        if len(tokens) >= 3 and tokens[1].text == "." and self.target(f, tokens[0]) in self.import_targets:
            pos = 2
        return self.types.get(self.target(f, tokens[pos]))

    def annotations(self, f, line):
        for i, tok in enumerate(line[:-2]):
            if tok.kind == "NAME" and line[i+1].text == ":":
                owner = self.nominal(f, line[i+2:])
                if owner:
                    self.types[f, tok.start] = owner
        words = [t.text for t in line]
        if "LEARN IT WELL" in words and ")" in words:
            owner = self.nominal(f, line[words.index(")") + 1:])
            if owner:
                fn = line[words.index("LEARN IT WELL") + 1]
                self.types[f, fn.start] = owner

    def bind_types(self, f, line):
        words = [t.text for t in line]
        value = self.types.get(self.target(f, line[-1]))
        if words[0] == "REPEAT" and "in" in words and value:
            self.types[f, line[words.index("in")-1].start] = value
        if words[0] not in {"STAY HERE", "LIQUID METAL"}:
            return
        eq = words.index("=")
        if eq == 2 and value:
            self.types[f, line[1].start] = value
        if words[eq+1] in HOST and (f, line[eq+1].start) not in self.links:
            # A checked I/O call binds its optional error last.
            self.types[f, line[eq-1].start] = "IoError"

    def member(self, f, tok, owner, kinds):
        if owner == "IoError":
            return
        candidates = [c for c in self.members[tok.text] if c[0] in kinds and
                      (owner is None or owner == c[1])]
        if len(candidates) != 1:
            self.issues.append(dict(code="ambiguous-member" if candidates else "unsupported",
                                    sites=[self.site(f, tok)] + [c[3] for c in candidates]))
            return
        kind, owner, loc, definition = candidates[0]
        self.member_uses.append(dict(kind=kind, owner=self.defs[owner][1],
                                     definition=definition, use=self.site(f, tok)))
        self.edit(f, tok, loc)
        if kind == "variant":
            self.types[f, tok.start] = owner
        elif loc in self.types:
            self.types[f, tok.start] = self.types[loc]

    def uses(self, f, tokens, scope, *, initializer=False):
        def select(tok, owner, kinds):
            # Draft initializers are resolved but not type-checked. Even a
            # unique field spelling cannot establish the receiver's type.
            if initializer and owner is None:
                self.issues.append(dict(code="unsupported", sites=[self.site(f, tok)]))
            else:
                self.member(f, tok, owner, kinds)

        calls = []
        indexes = []
        for i, tok in enumerate(tokens):
            if tok.text == "[":
                indexes.append(self.types.get(self.target(f, tokens[i-1])) if i else None)
            if tok.text == "]" and indexes:
                element = indexes.pop()
                if element:
                    self.types[f, tok.start] = element
            if tok.text == "(":
                calls.append(self.types.get(self.target(f, tokens[i-1])) if i else None)
            if tok.text == ")" and calls:
                result = calls.pop()
                if result:
                    self.types[f, tok.start] = result
            if tok.text == "self" and scope:
                self.types[f, tok.start] = self.receivers.get((f, scope[0]))
            if tok.kind != "NAME" or tok.start in self.edits[f]:
                continue
            loc = (f, tok.start)
            name = tok.text
            if loc in self.external:
                continue
            if loc in self.links:
                if self.links[loc][0] != name:
                    raise ValueError(f"reference span mismatch for {name}")
                self.edit(f, tok)
                constant = self.constants.get(self.links[loc][1])
                if constant:
                    use = self.site(f, tok)
                    constant["uses"].append(use)
                    if i+1 < len(tokens) and tokens[i+1].text == "(":
                        self.issues.append(dict(code="constant-call", sites=[constant["definition"], use]))
                continue
            prev = tokens[i-1].text if i else ""
            following = tokens[i+1].text if i+1 < len(tokens) else ""
            if prev == "." and i >= 2:
                base = tokens[i-2]
                receiver = self.target(f, base)
                if base.text in BUILTINS and base.start not in self.edits[f]:
                    continue
                if receiver in self.import_targets:
                    key = self.import_targets[receiver], name
                    if key in self.nominals:
                        self.edit(f, tok, self.nominals[key])
                        continue
                kinds = {"method", "variant"} if following == "(" else {"field", "variant"}
                select(tok, self.types.get(receiver), kinds)
            elif calls and following == "=":
                select(tok, calls[-1], {"field"})
            elif i == 0 and scope and (f, scope[-1]) in self.matches:
                owner = self.matches[f, scope[-1]]
                if not owner and self.uses_io and name in IO_VARIANTS:
                    if name in self.members:
                        self.issues.append(dict(code="ambiguous-io-arm", sites=[self.site(f, tok)]))
                    continue
                self.member(f, tok, owner, {"variant"})
            elif (name in HOST and following == "(") or name == "IoError":
                continue
            elif name in {"list", "map"} and following == ".":
                continue
            elif (self.units[f][0], name) in self.nominals:
                self.edit(f, tok, self.nominals[self.units[f][0], name])
            else:
                self.issues.append(dict(code="unsupported", sites=[self.site(f, tok)]))
        if tokens and tokens[0].text == "HOW DO I LOOK":
            self.matches[f, tokens[0].start] = self.types.get(self.target(f, tokens[-1]))

    def inspect(self):
        self.resolve()
        self.load_choices()
        self.nominals = {(self.units[f][0], word): (f, start)
                         for (f, start), (kind, word) in self.defs.items()
                         if kind in {"record", "enum", "interface", "import"}}
        all_lines = {}
        for f, (module, path, data) in self.units.items():
            lines = list(self.lines(self.root / path, data))
            self.declarations(f, module, lines)
            for _, line in lines:
                self.annotations(f, line)
            all_lines[f] = lines
        # Method implementations and their interface may be in different
        # files. Compare only after every declaration has been visited.
        for (f, start), (interface, name) in self.contracts.items():
            matches = [loc for kind, owner, loc, _ in self.members[name]
                       if kind == "method" and owner == interface]
            if len(matches) != 1:
                raise ValueError(f"unresolved interface method {name}")
            file_id, pos = matches[0]
            if self.edits[f][start][1] != self.edits[file_id][pos][1]:
                raise ValueError(f"method {name} needs matching interface and implementation choices")
        for loc, choice in self.choices.items():
            if loc not in self.applied:
                raise ValueError(f"expected a declaration in {choice['path']} at byte {choice['start']}")
        with tempfile.TemporaryDirectory() as tmp:
            for f, lines in all_lines.items():
                for scope, line in lines:
                    initializer = any((f, tok.start) in self.constants for tok in line[:3])
                    for seq in self.sequences(line, self.units[f][2], Path(tmp) / "expression.arn"):
                        self.uses(f, seq, scope, initializer=initializer)
                    self.bind_types(f, line)
        for f, start in (*self.defs, *self.links):
            if start not in self.edits[f]:
                raise ValueError(f"missing resolution site {f}:{start}")

    def moves(self, against):
        result = []
        for source in sorted(self.imports, key=lambda p: (-len(p.parts), str(p))):
            target = source.with_name(spelling(source.name))
            existing = {p.name for p in (self.root / source.parent).iterdir()}
            if source.name not in existing or target.name in existing - {source.name}:
                self.issues.append(dict(code="directory", target=str(target), sites=[self.imports[source]]))
                continue
            if against and exact(against, Path(str(source).upper())):
                continue
            temp = ".arnie-move-" + source.name
            while temp.casefold() in {name.casefold() for name in existing}:
                temp += "-"
            result.append({"from": str(source), "via": str(source.with_name(temp)), "to": str(target)})
        return result

    def preview(self, against):
        self.inspect()
        moves = self.moves(against)
        files = {}
        if not self.issues:
            for f, (_, rel, data) in self.units.items():
                dest = Path(str(rel.parent).upper()) / rel.name
                pieces = []
                pos = 0
                for start, (end, name) in sorted(self.edits[f].items()):
                    pieces.extend((data[pos:start], name.encode()))
                    pos = end
                new = b"".join(pieces) + data[pos:]
                if against:
                    if exact(against, dest) and (against / dest).read_bytes() == new:
                        continue
                elif data == new and dest == rel:
                    continue
                files[str(dest)] = new.decode()
        return dict(issues=self.issues, files=files, moves=[] if self.issues else moves)


def exact(root, path):
    # exists() alone cannot distinguish a case-only move on a default Mac.
    for part in path.parts:
        if not root.is_dir() or part not in {p.name for p in root.iterdir()}:
            return False
        root /= part
        if root.is_symlink():
            return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("name", "check", "preview"))
    parser.add_argument("value")
    parser.add_argument("--against", type=Path)
    parser.add_argument("--choices", type=Path, help="explicit declaration choices in JSON")
    parser.add_argument("--constants", action="store_true", help="report constant declarations and resolved uses")
    parser.add_argument("--members", action="store_true", help="report original member links")
    parser.add_argument("--driver", action="store_true", help="validate with the private driver ABI")
    parser.add_argument("--compiler", type=Path, default=ROOT / "build/arnie")
    args = parser.parse_args()
    if args.action == "name":
        if args.choices:
            parser.error("--choices requires check or preview")
        code = violation(args.value)
        print(json.dumps(dict(valid=not code, code=code)))
        return int(bool(code))
    try:
        project = Project(Path(args.value), args.compiler, args.driver, args.choices)
        plan = project.preview(args.against)
        if args.constants:
            plan["constants"] = list(project.constants.values())
        if args.members:
            plan["members"] = project.member_uses
    except (ValueError, OSError) as error:
        plan = dict(issues=[dict(code="project", message=str(error))], files={}, moves=[])
    if args.action == "check":
        del plan["files"], plan["moves"]
    print(json.dumps(plan, indent=2, ensure_ascii=False))
    return int(bool(plan["issues"]))


if __name__ == "__main__":
    sys.exit(main())

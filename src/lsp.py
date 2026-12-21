"""Stdio language server for standalone Arnie documents."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def send(**message):
    body = json.dumps(dict(message, jsonrpc="2.0")).encode()
    stream = sys.stdout.buffer
    stream.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
    stream.flush()


def messages():
    stream = sys.stdin.buffer
    while True:
        size = None
        while True:
            line = stream.readline(8192)
            if not line:
                return
            if line == b"\r\n":
                break
            name, value = line.split(b":", 1)
            if name.lower() == b"content-length":
                size = int(value)
        if size is None or not 0 < size <= 16 * 1024 * 1024:
            raise ValueError("invalid frame size")
        yield json.loads(stream.read(size).decode())


def offset(text, position):
    line, column = position["line"], position["character"]
    if type(line) != int or type(column) != int or min(line, column) < 0:
        raise ValueError
    lines = text.split("\n")
    data = lines[line].removesuffix("\r").encode("utf-16-le")
    if column * 2 > len(data):
        raise ValueError
    # Strict decoding also rejects a cursor between surrogate halves.
    return sum(len(s) + 1 for s in lines[:line]) + len(data[:column*2].decode("utf-16-le"))


def position(prefix):
    tail = prefix.rsplit("\n", 1)[-1].removesuffix("\r")
    return dict(line=prefix.count("\n"), character=len(tail.encode("utf-16-le")) // 2)


def span(data, start, end):
    return dict(start=position(data[:start].decode(errors="ignore")),
                end=position(data[:end].decode(errors="ignore")))


def patch(text, changes):
    for change in changes:
        replacement = change["text"]
        if not isinstance(replacement, str):
            raise ValueError
        if "range" not in change:
            text = replacement
            continue
        start = offset(text, change["range"]["start"])
        end = offset(text, change["range"]["end"])
        if end < start:
            raise ValueError
        text = text[:start] + replacement + text[end:]
    return text


def signature(symbol):
    name = symbol["name"]
    if "params" not in symbol:
        return symbol["kind"] + " " + name
    params = ", ".join(p["name"] + ": " + p["type"] for p in symbol["params"])
    results = ", ".join(symbol["results"])
    if len(symbol["results"]) > 1:
        results = "(" + results + ")"
    return ("DO IT " if symbol["effect"] else "") + f"{name}({params}) {results}"


class Document:
    def __init__(self, text, version):
        if type(version) != int or not isinstance(text, str):
            raise ValueError
        self.text = text
        self.version = version
        self.symbols = {}
        self.sites = {}
        self.names = {}
        self.kinds = {}
        self.calls = {}
        self.ranges = {}
        self.semicolon = None

    def analyze(self, path):
        data = self.text.encode()
        path.write_bytes(data)

        def compiler(*args):
            return subprocess.run([sys.argv[1], *args], capture_output=True)

        context = compiler("context", path, "--module", ".")
        if context.returncode:
            check = compiler("check", path, "--json")
            try:
                error = json.loads(check.stderr)
            except ValueError:
                error = dict(start=0, end=0, code="arnie", message="Cannot check document")
            start, end = error["start"], error["end"]
            diagnostic = dict(range=span(data, start, end), severity=1, source="arnie",
                              code=error["code"], message=error["message"])
            if (error["code"] == "E003" and error["message"] == "unexpected text after statement"
                    and start == end and re.compile(rb"; *(?:\r?\n|\Z)").match(data, start)):
                diagnostic["data"] = dict(version=self.version)
                self.semicolon = start, diagnostic
            return [diagnostic]

        for symbol in json.loads(context.stdout)["symbols"]:
            self.symbols[symbol["name"]] = signature(symbol)
        events = compiler("--bindings", "check", path)
        if events.returncode:
            return []
        for line in events.stdout.splitlines():
            start, target, value = json.loads(line)
            if isinstance(target, str):
                self.names[start] = value
                self.kinds[start] = target
                self.sites[start] = start
            else:
                self.sites[start] = target
                if value >= 0:
                    self.calls[start] = value

        # Convert disjoint identifier spans in one forward pass.
        previous = row = column = 0
        for start, target in sorted(self.sites.items()):
            name = self.names.get(target)
            if not name or not data.startswith(name.encode(), start):
                del self.sites[start]
                continue
            gap = data[previous:start]
            if b"\n" in gap:
                row += gap.count(b"\n")
                column = 0
                gap = gap.rsplit(b"\n", 1)[1]
            column += len(gap.decode().encode("utf-16-le")) // 2
            self.ranges[start] = dict(start=dict(line=row, character=column),
                                      end=dict(line=row, character=column + len(name)))
            column += len(name)
            previous = start + len(name)
        return []

    def actions(self, uri, params, path):
        bounds = params["range"]
        first = offset(self.text, bounds["start"])
        last = offset(self.text, bounds["end"])
        if first > last:
            raise ValueError
        context = params["context"]
        if not self.semicolon or "quickfix" not in context.get("only", ["quickfix"]):
            return []
        start, diagnostic = self.semicolon
        point = offset(self.text, diagnostic["range"]["start"])
        if diagnostic not in context["diagnostics"] or not first <= point <= last:
            return []

        # Only the compiler's point selects text. Never splice a client range.
        data = self.text.encode()
        path.write_bytes(data[:start] + data[start+1:])
        if subprocess.run([sys.argv[1], "check", path], capture_output=True).returncode:
            return []
        edit = dict(range=span(data, start, start+1), newText="")
        change = dict(textDocument=dict(uri=uri, version=self.version), edits=[edit])
        return [dict(title="Remove trailing semicolon", kind="quickfix",
                     diagnostics=[diagnostic], edit=dict(documentChanges=[change]))]

    def item(self, uri, decl):
        bounds = self.ranges[decl]
        return dict(uri=uri, name=self.names[decl], kind=12, range=bounds, selectionRange=bounds)

    def preview(self, uri, decl, uses, replacement, path):
        if (self.kinds[decl] in ("method", "body")
                or not re.fullmatch(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*", replacement)
                or len(replacement) > 63):
            raise ValueError
        data = self.text.encode()
        parts = []
        previous = 0
        for start in uses:
            parts.extend((data[previous:start], replacement.encode()))
            previous = start + len(self.names[decl])
        parts.append(data[previous:])
        candidate = Document(b"".join(parts).decode(), self.version)
        if candidate.analyze(path) or self.links() != candidate.links():
            raise ValueError
        return dict(changes={uri: [dict(range=self.ranges[i], newText=replacement) for i in uses]})

    def links(self):
        # A longer replacement shifts byte positions but must preserve every binding.
        order = {start: i for i, start in enumerate(sorted(self.sites))}
        return [(self.kinds.get(i), order[self.sites[i]]) for i in order]

    def navigate(self, method, uri, params, path):
        incoming = method == "callHierarchy/incomingCalls"
        cursor = params["item"]["selectionRange"]["start"] if incoming else params["position"]
        byte = len(self.text[:offset(self.text, cursor)].encode())
        decl = next((d for i, d in self.sites.items() if i <= byte < i + len(self.names[d])), None)
        if decl is None:
            return None
        uses = [i for i, target in sorted(self.sites.items()) if target == decl]
        if incoming:
            if params["item"]["name"] != self.names[decl]:
                return None
            callers = {}
            for i in uses:
                caller = self.calls.get(i)
                if caller in self.ranges:
                    callers.setdefault(caller, []).append(self.ranges[i])
            return [{"from": self.item(uri, key), "fromRanges": values}
                    for key, values in callers.items()]
        if method == "textDocument/prepareCallHierarchy":
            if self.kinds[decl] == "function":
                return [self.item(uri, decl)]
            return None
        if method == "textDocument/definition":
            return dict(uri=uri, range=self.ranges[decl])
        if method == "textDocument/references":
            return [dict(uri=uri, range=self.ranges[i]) for i in uses
                    if i != decl or params["context"]["includeDeclaration"]]
        return self.preview(uri, decl, uses, params["newName"], path)

    def query(self, cursor, hover):
        i = offset(self.text, cursor)
        start = i
        while start and self.text[start-1].isascii() and (
                self.text[start-1].isalnum() or self.text[start-1] == "_"):
            start -= 1
        if not hover:
            prefix = self.text[start:i]
            return [dict(label=name, detail=value) for name, value in self.symbols.items()
                    if name.startswith(prefix)]
        byte = len(self.text[:start].encode())
        decl = self.sites.get(byte)
        name = self.names.get(decl) if self.kinds.get(decl) in ("global", "function") else None
        if name in self.symbols and i < start + len(name):
            return dict(contents=dict(kind="plaintext", value=self.symbols[name]),
                        range=span(self.text.encode(), byte, byte + len(name)))


def publish(uri, diagnostics, **fields):
    send(method="textDocument/publishDiagnostics",
         params=dict(uri=uri, diagnostics=diagnostics, **fields))


def serve(path):
    documents = {}
    shutdown = False
    for request in messages():
        try:
            method = request["method"]
            params = request.get("params")
            result = None
            if method == "exit":
                return 0 if shutdown else 1
            if shutdown:
                raise ValueError
            if method == "initialize":
                result = dict(capabilities=dict(positionEncoding="utf-16", textDocumentSync=2,
                                                hoverProvider=True, completionProvider={},
                                                codeActionProvider=dict(codeActionKinds=["quickfix"]),
                                                referencesProvider=True, definitionProvider=True,
                                                callHierarchyProvider=True, renameProvider=True))
            elif method == "textDocument/codeAction":
                uri = params["textDocument"]["uri"]
                result = documents[uri].actions(uri, params, path)
            elif method in ("textDocument/references", "textDocument/definition",
                            "textDocument/prepareCallHierarchy", "callHierarchy/incomingCalls",
                            "textDocument/rename"):
                uri = params["item" if method == "callHierarchy/incomingCalls" else "textDocument"]["uri"]
                result = documents[uri].navigate(method, uri, params, path)
            elif method == "shutdown":
                shutdown = True
            elif method in ("textDocument/didOpen", "textDocument/didChange",
                            "textDocument/didClose", "textDocument/hover", "textDocument/completion"):
                doc = params["textDocument"]
                uri = doc["uri"]
                if not isinstance(uri, str):
                    raise ValueError
                if method == "textDocument/didClose":
                    documents.pop(uri, None)
                    publish(uri, [])
                elif method in ("textDocument/hover", "textDocument/completion"):
                    result = documents[uri].query(params["position"], method == "textDocument/hover")
                else:
                    if method == "textDocument/didOpen":
                        text = doc["text"]
                    else:
                        previous = documents[uri]
                        if doc["version"] <= previous.version:
                            continue
                        text = patch(previous.text, params["contentChanges"])
                    current = Document(text, doc["version"])
                    diagnostics = current.analyze(path)
                    documents[uri] = current
                    publish(uri, diagnostics, version=current.version)
            elif "id" in request:
                send(id=request["id"], error=dict(code=-32601, message="Method not found"))
                continue
            if "id" in request:
                send(id=request["id"], result=result)
        except (KeyError, IndexError, TypeError, ValueError):
            if "id" in request:
                send(id=request["id"], error=dict(code=-32602, message="Invalid parameters"))
    return 0


with tempfile.TemporaryDirectory() as directory:
    try:
        sys.exit(serve(Path(directory, "main.arn")))
    except (OSError, ValueError):
        sys.exit(2)

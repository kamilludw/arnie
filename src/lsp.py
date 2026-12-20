"""Stdio language server for standalone Arnie documents."""
import json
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
            return [dict(range=span(data, error["start"], error["end"]), severity=1,
                         source="arnie", code=error["code"], message=error["message"])]

        for symbol in json.loads(context.stdout)["symbols"]:
            self.symbols[symbol["name"]] = signature(symbol)
        # Only compiler-recognized identifier sites qualify for hover.
        sites = compiler("--name-sites", "check", path)
        if not sites.returncode:
            for line in sites.stdout.splitlines():
                event = json.loads(line)
                if isinstance(event, list) and len(event) == 5 and event[0] == str(path):
                    self.sites[event[1]] = event[4]
        return []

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
        name = self.sites.get(byte)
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
                                                hoverProvider=True, completionProvider={}))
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

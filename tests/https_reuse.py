"""Count verified HTTP/1.1 sessions and check the request stream on loopback."""
import http.server
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import threading
import time


class Fixture(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self):
        super().setup()
        self.session = len(sessions)
        sessions.append(threading.Event())

    def finish(self):
        super().finish()
        sessions[self.session].set()

    def log_message(self, *args):
        pass

    def do_GET(self):
        data = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        seen.append((self.command, self.path, data, self.headers.get("Authorization"),
                     self.headers.get("Cookie"), self.headers.get("X-Test")))
        ids.append(self.session)
        if self.path == "/drop":
            self.close_connection = True
            return
        if self.path == "/change":
            (root/"ca.pem").write_bytes((root/"other.pem").read_bytes())
        if self.path == "/stale":
            self.close_connection = True  # No Connection: close hint.
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.send_header("Set-Cookie", "test=unused")
        self.end_headers()
        if self.path == "/slow":
            time.sleep(.6)
        if self.command != "HEAD":
            try:
                self.wfile.write(b"ok")
            except OSError:
                pass

    do_HEAD = do_POST = do_GET


def exercise(compiler, first, second):
    expected, groups, output = [], [], []
    source = ["IT'S SHOWTIME"]

    def request(group, path, method="GET", ca="ca.pem", port=first, ms=3000,
                limit=2, error=None, custom=False):
        i = len(output)
        url = f"https://127.0.0.1:{port}/{path}"
        data = "test" if method == "POST" else ""
        fields = '["authorization: test", "COOKIE: test=one", "X-Test: one"]' if custom else '[]'
        match = "" if method == "HEAD" else "ok"
        source.extend([
            f'    STAY HERE S_{i}, B_{i}, E_{i} = ioHttpsRequest("{method}", "{url}", {fields}, bytes.encode("{data}"), "{ca}", {ms}, {limit})',
            f'    WHAT IF THIS IS A DREAM E_{i} != NO CHANCE',
            f'        TALK TO THE HAND E_{i} == IoError.{error or "Argument"}',
            '    I GUESS NOT',
            f'        TALK TO THE HAND S_{i}',
            f'        TALK TO THE HAND B_{i} == bytes.encode("{match}")',
        ])
        output.append("AFFIRMATIVE\n" if error else "200\nAFFIRMATIVE\n")
        if group is not None:
            headers = ("test", "test=one", "one") if custom else (None, None, None)
            expected.append((method, "/"+path, data.encode(), *headers))
            groups.append(group)

    for i in range(9):
        request(i//8, str(i), "HEAD" if i == 1 else "GET", limit=0 if i == 1 else 2)
    request(2, "other-port", port=second)
    request(3, "back")
    request(4, "custom", custom=True)
    request(5, "plain")
    request(6, "drop", "POST", error="Open")
    request(7, "stale")
    request(8, "next")
    request(8, "slow", ms=250, error="Timeout")
    request(9, "after")
    request(9, "short", limit=1, error="Read")
    request(10, "new")
    request(None, "cancel", ms=0, error="Timeout")
    request(11, "resumed")
    request(12, "same-bytes", ca="copy.pem")
    request(None, "platform", ca="", error="Open")
    request(13, "trusted")
    request(13, "change")
    request(None, "replaced", error="Open")
    request(14, "last", ca="copy.pem")

    for i, target in enumerate(("/one?q=1", "/two")):
        source.extend([
            f'    STAY HERE DATA_{i}, ERR_{i} = ioHttpsGet({first}, "{target}", "copy.pem", 3000)',
            f'    WHAT IF THIS IS A DREAM ERR_{i} != NO CHANCE',
            '        TALK TO THE HAND NEGATIVE',
            '    I GUESS NOT',
            f'        TALK TO THE HAND DATA_{i} == bytes.encode("ok")',
        ])
        output.append("AFFIRMATIVE\n")
        expected.append(("GET", target, b"", None, None, None))
        groups.append(14)
    request(14, "reset", ca="copy.pem")
    request(15, "big", ca="big.pem")
    request(16, "big", ca="big.pem")

    path = root/"main.arn"
    path.write_text("\n".join(source)+"\n")
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    with (root/"main.c").open("wb") as out:
        subprocess.run([compiler, "emit-c", path], stdout=out, check=True)
    subprocess.run(["cc", "-std=c17", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                    "main.c", "-lcurl", "-o", "app"], cwd=root, check=True)
    result = subprocess.run(["./app"], cwd=root, capture_output=True, timeout=20, check=True)
    assert result.stdout.decode() == "".join(output) and not result.stderr, result
    assert seen == expected, seen
    assert all(event.wait(2) for event in sessions), "open socket after exit"
    print(f"{len(seen)} requests, {len(sessions)} TLS handshakes, first nine used {len(set(ids[:9]))}")
    assert len(set(ids[-6:-2])) == 1, ids[-6:-2]
    assert ids == groups, ids


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    sessions, seen, ids = [], [], []
    (root/"config").write_text("""[req]
distinguished_name = dn
[dn]
[tls]
subjectAltName = IP:127.0.0.1
basicConstraints = critical,CA:TRUE
""")
    for name in ("ca", "other"):
        subprocess.run(["openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout",
                        "-out", name+".key"], cwd=root, check=True)
        subprocess.run(["openssl", "req", "-new", "-x509", "-key", name+".key", "-days", "1",
                        "-subj", "/CN=test", "-config", "config", "-extensions", "tls",
                        "-out", name+".pem"], cwd=root, check=True)
    (root/"copy.pem").write_bytes((root/"ca.pem").read_bytes())
    (root/"big.pem").write_bytes((root/"ca.pem").read_bytes().ljust(65537, b"\n"))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(root/"ca.pem", root/"ca.key")
    server = http.server.ThreadingHTTPServer
    with server(("127.0.0.1", 0), Fixture) as a, server(("127.0.0.1", 0), Fixture) as b:
        for fixture in (a, b):
            fixture.socket = context.wrap_socket(fixture.socket, server_side=True)
            threading.Thread(target=fixture.serve_forever, daemon=True).start()
        try:
            exercise(Path(sys.argv[1]).resolve(), a.server_port, b.server_port)
        finally:
            a.shutdown()
            b.shutdown()

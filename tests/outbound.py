"""Offline HTTPS tests. Only the loopback fixture receives traffic."""
import http.server
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time

compiler = Path(sys.argv[1]).resolve()
measure = "--measure" in sys.argv
seen = []
samples = []


class Handler(http.server.BaseHTTPRequestHandler):
    def do_HEAD(self):
        seen.append(self.path)
        self.send_response(200)
        self.send_header("Content-Length", "99")
        self.end_headers()

    def do_POST(self):
        seen.append(self.path)
        if measure and self.path == "/" and len(seen) in (5, 29, 54):
            files = subprocess.check_output(["lsof", "-nP", "-p", str(child.pid), "-Ff"])
            descriptors = sum(line[1:].isdigit() for line in files.splitlines() if line.startswith(b"f"))
            rss = int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(child.pid)]))
            samples.append((descriptors, rss))
        assert self.headers["X-Trace"] == "one"
        assert self.headers["Content-Type"] == "application/octet-stream"
        assert self.rfile.read(int(self.headers["Content-Length"])) == b"ping"
        self.send_response(302 if self.path == "/redirect" else 409)
        self.send_header("Content-Length", "3")
        if self.path == "/redirect":
            self.send_header("Location", f"https://127.0.0.1:{sink.getsockname()[1]}/")
        self.end_headers()
        if self.path == "/slow":
            time.sleep(.6)
        try:
            self.wfile.write(b"ok\0")
        except OSError:
            pass

    def log_message(self, *args):
        pass


def certificates():
    def openssl(*args):
        subprocess.run(["openssl", *args], cwd=root, check=True, capture_output=True)
    for name in ("ca", "peer"):
        openssl("ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", name+".key")
    (root / "config").write_text("""[req]
distinguished_name = dn
[dn]
[root]
basicConstraints = critical,CA:TRUE
keyUsage = critical,keyCertSign,cRLSign
[peer]
subjectAltName = IP:127.0.0.1
extendedKeyUsage = serverAuth
""")
    openssl("req", "-new", "-x509", "-key", "ca.key", "-days", "2", "-subj", "/CN=issuer",
            "-config", "config", "-extensions", "root", "-out", "ca.pem")
    openssl("req", "-new", "-key", "peer.key", "-subj", "/CN=test", "-config", "config", "-out", "peer.csr")
    openssl("x509", "-req", "-in", "peer.csr", "-CA", "ca.pem", "-CAkey", "ca.key", "-set_serial", "1",
            "-extfile", "config", "-extensions", "peer", "-out", "peer.pem")


def check_errors():
    call = 'ioHttpsRequest("POST", "https://localhost/", [], bytes.encode(""), "", 1, 1)'
    for stmt, code in [
        ("STAY HERE _, _, _ = " + call.replace("[]", "[1]"), "E010"),
        ("STAY HERE _, _, _ = ioHttpsRequest(\"POST\")", "E021"),
        ("STAY HERE S, _, _ = " + call, "E020"),
        ("STAY HERE _, DATA, E = " + call + "\n    TALK TO THE HAND DATA", "E010"),
        ("STAY HERE _, _, _ = " + call, "E018"),
    ]:
        prefix, suffix = "IT'S SHOWTIME\n    ", "\n"
        if code == "E018":
            prefix = "LEARN IT WELL PURE() int\n    "
            suffix = "\n    TAKE IT BACK 1\n\nIT'S SHOWTIME\n    TALK TO THE HAND PURE()\n"
        path.write_text(prefix + stmt + suffix)
        p = subprocess.run([compiler, "check", path], capture_output=True, text=True)
        assert p.returncode == 1 and code in p.stderr, p


def exercise(port):
    global child
    url = f"https://127.0.0.1:{port}"
    program = """DO IT LEARN IT WELL ARG(N: int) int
    TALK TO THE HAND N
    TAKE IT BACK N

IT'S SHOWTIME
"""
    expected = []
    def case(label, route="/", ca="ca.pem", limit="3", budget="3000", host=url,
             method="POST", body="ping", headers='["X-Trace: one", "Content-Type: application/octet-stream"]'):
        nonlocal program
        i = len(expected)
        program += f'    STAY HERE STATUS_{i}, DATA_{i}, ERR_{i} = ioHttpsRequest("{method}", "{host}{route}", {headers}, bytes.encode("{body}"), "{ca}", {budget}, {limit})\n'
        program += f"    WHAT IF THIS IS A DREAM ERR_{i} != NO CHANCE\n"
        program += f"        TALK TO THE HAND ERR_{i} == IoError.{label if isinstance(label, str) else 'Argument'}\n"
        match = 'bytes.encode("")' if method == "HEAD" else 'bytes.concat(bytes.encode("ok"), bytes.fromInt(0))'
        program += f"    I GUESS NOT\n        TALK TO THE HAND STATUS_{i}\n        TALK TO THE HAND DATA_{i} == {match}\n"
        expected.append(f"{label}\nAFFIRMATIVE\n" if isinstance(label, int) else "AFFIRMATIVE\n")

    case("Timeout", budget="ARG(0)", limit="ARG(3)")
    case("Argument", host="http://127.0.0.1")
    case("Argument", headers='["Host: elsewhere"]')
    case("Argument", headers='["X: one\\r\\nBad: yes"]')
    case("Argument", limit="65537")
    case("Argument", method="CONNECT")
    case("Argument", method="GET")
    case("Argument", headers='["content-length: 5"]')
    case(200, "/head", method="HEAD", body="", limit="0")
    case("Timeout", "/slow", budget="250")
    case("Read", limit="2")
    case(302, "/redirect")
    case("Open", ca="")
    case("Open", host=f"https://localhost:{port}")
    rounds = 50 if measure else 3
    for _ in range(rounds):
        case(409)
        case("Open", ca="")
    path.write_text(program)
    subprocess.run([compiler, "fmt", path, "--check"], check=True)
    source = root / "main.c"
    with source.open("wb") as out:
        subprocess.run([compiler, "emit-c", path], stdout=out, check=True)
    flags = ["-O2"] if measure else ["-fsanitize=address,undefined", "-fno-sanitize-recover=all"]
    subprocess.run(["cc", "-std=c17", *flags, source, "-lcurl", "-o", root/"main"], check=True)
    with subprocess.Popen(["./main"], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        child = proc
        out, err = proc.communicate(timeout=30)
        assert proc.returncode == 0 and not err and out.decode() == "0\n3\n" + "".join(expected), (out, err)
    assert seen == ["/head", "/slow", "/", "/redirect"] + ["/"] * rounds, seen
    if measure:
        print("50 successful exchanges alternating with 50 TLS failures. Open descriptors and RSS in KiB", samples)
        assert len(samples) == 3 and samples[-1][0] <= samples[0][0] + 2
    sink.setblocking(False)
    try:
        sink.accept()
    except BlockingIOError:
        return
    raise AssertionError("redirect followed")


with tempfile.TemporaryDirectory() as tmp, socket.socket() as sink:
    root = Path(tmp)
    path = root / "main.arn"
    check_errors()
    certificates()
    sink.bind(("127.0.0.1", 0))
    sink.listen()
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(root/"peer.pem", root/"peer.key")
        server.socket = context.wrap_socket(server.socket, server_side=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            exercise(server.server_port)
        finally:
            server.shutdown()

example = Path("examples/network/outbound.arn")
subprocess.run([compiler, "fmt", example, "--check"], check=True)
p = subprocess.run([compiler, "run", example], capture_output=True, check=True)
assert p.stdout == Path("tests/output/outbound.txt").read_bytes() and not p.stderr, p

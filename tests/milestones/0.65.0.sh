#!/bin/sh
set -eu
d=$(mktemp -d) || exit 2
trap 'rm -rf "$d"' EXIT
cd "$d" || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL FETCH(PORT: int, CA: string) bool
    STAY HERE BODY, ISSUE = ioHttpsGet(PORT, "/test", CA, 3000)
    WHAT IF THIS IS A DREAM ISSUE != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK BODY == bytes.encode("ok")

IT'S SHOWTIME
    TALK TO THE HAND FETCH(12345, "ca.pem")
    TALK TO THE HAND FETCH(12345, "other.pem")
    TALK TO THE HAND FETCH(12345, "ca.pem")
    TALK TO THE HAND FETCH(12345, "ca.pem")
ARN
"$1" emit-c main.arn >main.c 2>err || {
    status=$?
    cat err >&2
    if [ "$status" = 1 ] && grep -Fxq 'main.arn:2:29: E004: expected SCREAMING_SNAKE_CASE, try IO_HTTPS_GET' err; then
        echo 'RED: ioHttpsGet rejected before verified loopback exchange'
        exit 1
    fi
    exit 2
}
"$1" fmt main.arn --check || exit 2
sh -e <<'CERTS' || exit 2
set -eu
for name in ca other peer; do
    openssl ecparam -name prime256v1 -genkey -noout -out "$name.key"
done
cat >config <<'EOF'
[req]
distinguished_name = dn
[dn]
[root]
basicConstraints = critical,CA:TRUE
keyUsage = critical,keyCertSign,cRLSign
[ca]
default_ca = local
[local]
database = index
new_certs_dir = .
certificate = ca.pem
private_key = ca.key
serial = serial
default_md = sha256
default_days = 2
policy = required
unique_subject = no
[required]
commonName = supplied
[valid]
subjectAltName = IP:127.0.0.1
extendedKeyUsage = serverAuth
[mismatch]
subjectAltName = IP:127.0.0.2
extendedKeyUsage = serverAuth
EOF
for name in ca other; do
    openssl req -new -x509 -key "$name.key" -days 3 -subj "/CN=$name" -config config -extensions root -out "$name.pem"
done
: >index
echo 10 >serial
openssl req -new -key peer.key -subj /CN=local -config config -out peer.csr
issue() {
    openssl ca -batch -config config -in peer.csr "$@" 2>ca.log || { cat ca.log >&2; exit 2; }
}
issue -extensions valid -out valid.pem
issue -extensions mismatch -out mismatch.pem
issue -extensions valid -out expired.pem -startdate 200101000000Z -enddate 200102000000Z
CERTS
python3 - "$1" <<'PY' || exit 2
from pathlib import Path
import socket, ssl, subprocess, sys
with socket.socket() as server:
    server.bind(("127.0.0.1", 0))
    server.listen()
    server.settimeout(5)
    path = Path("main.arn")
    path.write_text(path.read_text().replace("12345", str(server.getsockname()[1])))
    subprocess.run([sys.argv[1], "build", path, "-o", "main"], check=True)
    with subprocess.Popen(["./main"], stdout=subprocess.PIPE) as p:
        for i, cert in enumerate(["valid", "valid", "expired", "mismatch"]):
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(cert + ".pem", "peer.key")
            conn, _ = server.accept()
            conn.settimeout(5)
            try:
                with context.wrap_socket(conn, server_side=True) as peer:
                    with peer.makefile("rb") as stream:
                        line = stream.readline()
                        if i:
                            assert not line, line
                            continue
                        assert line == b"GET /test HTTP/1.1\r\n", line
                        while stream.readline() not in (b"", b"\r\n"):
                            pass
                        peer.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
            except (ssl.SSLError, ConnectionResetError):
                if not i:
                    raise
        out, _ = p.communicate(timeout=5)
        assert p.returncode == 0 and out == b"AFFIRMATIVE\n" + 3*b"NEGATIVE\n", out
PY

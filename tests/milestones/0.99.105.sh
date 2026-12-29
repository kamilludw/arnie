#!/bin/sh
set -eu
[ "$#" = 1 ] || exit 2
tmp=$(mktemp -d) || exit 2
trap 'rm -rf "$tmp"' EXIT
cd "$tmp" || exit 2
cat >config <<'EOF' || exit 2
[req]
distinguished_name = dn
[dn]
[tls]
subjectAltName = IP:127.0.0.1
basicConstraints = critical,CA:TRUE
EOF
openssl ecparam -name prime256v1 -genkey -noout -out key || exit 2
openssl req -new -x509 -key key -days 1 -subj /CN=test -config config -extensions tls -out ca.pem || exit 2
cat >main.arn <<'ARN' || exit 2
DO IT LEARN IT WELL FETCH(URL: string) bool
    STAY HERE STATUS, BODY, ERR = ioHttpsRequest("GET", URL, [], bytes.encode(""), "ca.pem", 3000, 2)
    WHAT IF THIS IS A DREAM ERR != NO CHANCE
        TAKE IT BACK NEGATIVE
    TAKE IT BACK STATUS == 200 && BODY == bytes.encode("ok")

IT'S SHOWTIME
    STAY HERE URL, ERR = ioArgument(0)
    WHAT IF THIS IS A DREAM ERR == NO CHANCE
        TALK TO THE HAND FETCH(URL)
        TALK TO THE HAND FETCH(URL)
ARN
"$1" fmt main.arn --check || exit 2
"$1" build main.arn -o app || exit 2
python3 - <<'PY' >count || exit 2
import http.server, ssl, subprocess, threading

class Fixture(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def setup(self):
        super().setup()
        sessions.append(self.connection)
    def do_GET(self):
        requests.append(self.path)
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")
    def log_message(self, *args):
        pass

requests, sessions = [], []
with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain("ca.pem", "key")
    server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    result = subprocess.run(["./app", f"https://127.0.0.1:{server.server_port}/"],
                            capture_output=True, timeout=10, check=True)
    if result.stdout != b"AFFIRMATIVE\n" * 2 or result.stderr or requests != ["/", "/"]:
        raise RuntimeError((requests, result))
    print(len(sessions))
PY
case "$(cat count)" in
    1) exit 0 ;;
    2) echo 'RED: two successful GETs to the same loopback origin used two TLS handshakes'
       exit 1 ;;
    *) exit 2 ;;
esac

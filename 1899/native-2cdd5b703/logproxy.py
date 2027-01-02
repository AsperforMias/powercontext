"""Loopback pass-through proxy that logs method, path+query and status of each request.

Usage: logproxy.py <listen-port> <upstream-port> <log-file> [<arm-file> <upstream-pid-file>]

Each forwarded request is logged once, when its upstream response arrives:
    <UTC> <METHOD> <path?query> -> <status>
If the upstream Server cannot answer, the request is logged as upstream-unavailable and the
client connection is closed without a response.

Failure injection (optional): while <arm-file> exists and holds "<METHOD> <path-prefix> <seconds>",
a matching request first pauses the real upstream Server process with SIGSTOP, is then forwarded
unchanged, and SIGCONT resumes the Server after <seconds>. The pause and resume are logged as
lines starting with "#". Nothing is answered by the proxy itself.
"""
import http.client, os, signal, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LISTEN, UPSTREAM, LOG = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
ARM = sys.argv[4] if len(sys.argv) > 4 else None
PIDFILE = sys.argv[5] if len(sys.argv) > 5 else None
HOP = {"connection", "keep-alive", "transfer-encoding", "te", "trailer", "upgrade", "proxy-authorization", "proxy-authenticate"}
LOCK = threading.Lock()


def now():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def log(line):
    with LOCK, open(LOG, "a") as f:
        f.write(line + "\n")


def maybe_pause(method, path):
    if not ARM or not os.path.exists(ARM):
        return
    try:
        arm_method, prefix, seconds = open(ARM).read().split()
    except ValueError:
        return
    if method != arm_method or not path.startswith(prefix):
        return
    pid = int(open(PIDFILE).read().strip())
    os.kill(pid, signal.SIGSTOP)
    log(f"# {now()} SIGSTOP Server pid {pid} on arrival of {method} {path}; SIGCONT in {seconds}s")

    def resume():
        os.kill(pid, signal.SIGCONT)
        log(f"# {now()} SIGCONT Server pid {pid}")

    threading.Timer(float(seconds), resume).start()


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def _do(self):
        n = int(self.headers.get("content-length") or 0)
        body = self.rfile.read(n) if n else None
        hdrs = {k: v for k, v in self.headers.items() if k.lower() not in HOP}
        maybe_pause(self.command, self.path)
        c = http.client.HTTPConnection("127.0.0.1", UPSTREAM, timeout=120)
        try:
            c.request(self.command, self.path, body=body, headers=hdrs)
            r = c.getresponse(); data = r.read()
        except OSError as e:
            log(f"{now()} {self.command} {self.path} -> upstream-unavailable ({type(e).__name__})")
            self.close_connection = True
            return
        try:
            self.send_response(r.status, r.reason)
            for k, v in r.getheaders():
                if k.lower() not in HOP and k.lower() != "content-length":
                    self.send_header(k, v)
            self.send_header("content-length", str(len(data)))
            self.end_headers(); self.wfile.write(data)
        except OSError as e:
            log(f"{now()} {self.command} {self.path} -> {r.status} (client gone: {type(e).__name__})")
            return
        finally:
            c.close()
        log(f"{now()} {self.command} {self.path} -> {r.status}")
    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = _do

ThreadingHTTPServer(("127.0.0.1", LISTEN), H).serve_forever()

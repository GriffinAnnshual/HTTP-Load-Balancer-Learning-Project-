import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import requests
import threading
import time


ports = [int(p) for p in sys.argv[1:]]
BACKENDS = [f"http://localhost:{p}" for p in ports]

healthy_backends = set(BACKENDS)
connections = {b: 0 for b in BACKENDS}
lock = threading.Lock()


def health_check():
    global healthy_backends
    while True:
        new_healthy = set()
        for b in BACKENDS:
            try:
                requests.get(b, timeout=1)
                new_healthy.add(b)
            except:
                pass
        with lock:
            healthy_backends = new_healthy
        time.sleep(2)


def get_least_connection_backend():
    with lock:
        return min(healthy_backends, key=lambda b: connections[b])


class LoadBalancerHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        with lock:
            if not healthy_backends:
                self.send_response(503)
                self.end_headers()
                self.wfile.write(b"No healthy backends")
                return

        backend = get_least_connection_backend()

        with lock:
            connections[backend] += 1

        try:
            resp = requests.get(backend, timeout=2)
            self.send_response(resp.status_code)
            self.end_headers()
            self.wfile.write(resp.content)
        except:
            self.send_response(502)
            self.end_headers()
            self.wfile.write(b"Backend failed")
        finally:
            with lock:
                connections[backend] -= 1


threading.Thread(target=health_check, daemon=True).start()

server = ThreadingHTTPServer(("0.0.0.0", 8000), LoadBalancerHandler)
print(f"Load balancer running on port 8000 with backends: {ports}")
server.serve_forever()

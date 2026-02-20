import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

# Get values from terminal
port = int(sys.argv[1])
name = sys.argv[2]


class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain")
        self.end_headers()
        self.wfile.write(f"Hello from {name}".encode())


server = HTTPServer(("localhost", port), SimpleHandler)
print(f"{name} running on port {port}")
server.serve_forever()

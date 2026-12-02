from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers["Content-Length"])
        data = json.loads(self.rfile.read(length))

        print(json.dumps(data), flush=True)

        self.send_response(202)
        self.end_headers()
        self.wfile.write(b"Accepted")

    def log_message(self, format, *args):
        pass


server = ThreadingHTTPServer(("0.0.0.0", 8080), Handler)
print("Test server started on port 8080")
server.serve_forever()

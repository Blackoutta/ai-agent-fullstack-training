"""Local teaching server; the two public demo tokens are not production auth."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
from .tickets import list_tickets

DEMO_TOKENS = {"Bearer demo-acme": "acme", "Bearer demo-other": "other"}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        tenant = DEMO_TOKENS.get(self.headers.get("Authorization"))
        if url.path != "/tickets":
            status, body = 404, {"error": {"code": "NOT_FOUND"}}
        elif tenant is None:
            status, body = 401, {"error": {"code": "UNAUTHORIZED"}}
        else:
            query = parse_qs(url.query, keep_blank_values=True)
            if any(len(v) != 1 for v in query.values()):
                status, body = 400, {"error": {"code": "DUPLICATE_PARAMETER"}}
            else:
                status, body = list_tickets({k: v[0] for k, v in query.items()}, tenant)
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *_):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Teaching API http://127.0.0.1:{server.server_port}/tickets", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

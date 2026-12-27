#!/usr/bin/env python3
"""Loopback-only preview of the new inspector and its explicit dev page assets."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import argparse
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    app = ROOT / "farit/results/bbox_inspector_goldv13.html"
    data = json.loads((ROOT / "farit/results/bbox_inspector_goldv13.json").read_text())
    assert data["configuration"]["split"] == "dev"
    allowed = {"/": app, "/bbox_inspector_goldv13.html": app}
    for doc in data["documents"].values():
        for page in doc["pages"]:
            allowed["/" + page["image"].removeprefix("../")] = ROOT / page["repository_path"]

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = allowed.get(unquote(urlsplit(self.path).path))
            if path is None:
                self.send_error(404)
                return
            content = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8" if path == app else "image/jpeg")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(content)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Local: http://127.0.0.1:{server.server_port}/bbox_inspector_goldv13.html", flush=True)
    print("Only this inspector and its dev JPEG page assets are served.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

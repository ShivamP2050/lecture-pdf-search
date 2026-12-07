"""Serve a local, in-memory PDF search app."""

from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlsplit

from search import SearchIndex, extract_pdf


documents = {}
index = SearchIndex([])
lock = Lock()


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, data, status=200):
        self.send(status, json.dumps(data).encode(), "application/json")

    def do_GET(self):
        request = urlsplit(self.path)
        if request.path == "/":
            page = Path(__file__).with_name("index.html").read_bytes()
            self.send(200, page, "text/html; charset=utf-8")
        elif request.path == "/library":
            with lock:
                names = list(documents)
            self.send_json({"documents": names})
        elif request.path == "/search":
            params = parse_qs(request.query)
            query = params.get("q", [""])[0]
            method = params.get("method", ["bm25"])[0]
            with lock:
                current = index
            try:
                matches = current.search(query, method)
            except ValueError as error:
                self.send_json({"error": str(error)}, 400)
                return
            results = [dict(asdict(passage), score=score) for passage, score in matches]
            self.send_json({"results": results})
        else:
            self.send_json({"error": "Page not found."}, 404)

    def do_POST(self):
        global index
        request = urlsplit(self.path)
        # The browser can call these local write routes only from the app's origin.
        origin = self.headers.get("Origin")
        if origin and origin not in {"http://127.0.0.1:8000", "http://localhost:8000"}:
            self.send_json({"error": "Invalid request origin."}, 403)
            return
        if request.path == "/clear":
            with lock:
                documents.clear()
                index = SearchIndex([])
            self.send_json({"documents": []})
            return
        if request.path != "/upload":
            self.send_json({"error": "Page not found."}, 404)
            return
        name = parse_qs(request.query).get("name", [""])[0]
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not name.lower().endswith(".pdf"):
                raise ValueError("Choose a PDF file.")
            if not 0 < length <= 20 * 1024 * 1024:
                raise ValueError("Each PDF must be between 1 byte and 20 MB.")
            passages = extract_pdf(name, self.rfile.read(length))
        except ValueError as error:
            self.send_json({"error": str(error)}, 400)
            return
        with lock:
            updated = dict(documents)
            updated[name] = passages
            index = SearchIndex(passage for group in updated.values() for passage in group)
            documents[name] = passages
            names = list(documents)
        self.send_json({"documents": names, "passages": len(passages)})


if __name__ == "__main__":
    address = ("127.0.0.1", 8000)
    with ThreadingHTTPServer(address, Handler) as server:
        print("Open http://127.0.0.1:8000", flush=True)
        server.serve_forever()

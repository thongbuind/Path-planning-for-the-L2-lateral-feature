import argparse
import http.client
import json
import os
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from review_store import ReviewError, read_reviews, save_review
from latest_benchmark import latest_benchmark

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(ROOT)
DOCS = Path(PROJECT) / "docs"
DOCS_ONLY = {"simulation-handbook", "simulation-runbook"}
DOC_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
EN_DOCUMENT = re.compile(r"/en/(versions\.json|[a-z0-9][a-z0-9-]{0,63}\.md)")
MAX_BODY = 2 * 1024 * 1024
MAX_REVIEW_BODY = 64 * 1024
STATIC_ROOT = Path(ROOT).resolve()
STUDY_FIGURE = "research/studies/PP-TS-013-comfort-line/sample-r171-sbend.png"
WORKBENCH = urlsplit(os.environ.get("PP_WORKBENCH_URL", "http://127.0.0.1:8793"))
WORKBENCH_DOWN = ("Workbench chưa chạy. Chạy: python3 -m workbench.server "
                  "(hoặc mở thẳng http://127.0.0.1:8793/)")
STATIC_PATHS = {
    "index.html", "report.html", "style.css", "reviews.css",
    "app.js", "cards.js", "docmd.js", "diagrams.js", "reviews.js",
    "home", "home/index.html", "technical-documents", "technical-documents/index.html",
    "benchmark", "benchmark/index.html", "path-planner", "path-planner/index.html",
}
BENCHMARK_FILES = {
    "report.html", "report-details.html", "report-en.html", "report-en-details.html",
    "results.jsonl", "generation.json", "conformance.json",
}


def benchmark_file(path):
    prefix = "/benchmark/run/"
    if path.startswith(prefix):
        name = path[len(prefix):]
        if name in BENCHMARK_FILES:
            return name
        if name in {"suite/results.jsonl", "suite/generation.json", "suite/conformance.json"}:
            return name.removeprefix("suite/")
    return None


def doc_path(path):
    m = re.fullmatch(r"/api/docs/([^/?#]+)", path)
    if not m:
        return None
    doc_id = m.group(1)
    if not DOC_ID.fullmatch(doc_id) or doc_id in DOCS_ONLY:
        return None
    p = str(DOCS / "vi" / (doc_id + ".md"))
    return p if os.path.isfile(p) else None


def etag(p):
    return '"%d"' % os.stat(p).st_mtime_ns


class Handler(SimpleHTTPRequestHandler):
    def _origin_ok(self):
        origin = self.headers.get("Origin")
        port = self.server.server_port
        return origin is None or origin in (f"http://127.0.0.1:{port}", f"http://localhost:{port}")

    def proxy(self, method):
        """Chuyển tiếp /simulation/api/* sang Workbench; stream từng dòng sự kiện."""
        if method == "POST" and not self._origin_ok():
            return self.send_json(403, {"error": "origin không được phép"})
        body = None
        if method == "POST":
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_REVIEW_BODY:
                return self.send_json(413, {"error": "yêu cầu quá lớn"})
            body = self.rfile.read(length)
        headers = {k: self.headers[k] for k in ("Content-Type", "Idempotency-Key") if self.headers.get(k)}
        conn = http.client.HTTPConnection(WORKBENCH.hostname, WORKBENCH.port or 80, timeout=None)
        try:
            conn.request(method, self.path[len("/simulation"):], body, headers)
            resp = conn.getresponse()
        except OSError:
            conn.close()
            return self.send_json(503, {"error": WORKBENCH_DOWN})
        try:
            self.send_response(resp.status)
            for name in ("Content-Type", "Content-Length", "Content-Disposition"):
                if resp.getheader(name):
                    self.send_header(name, resp.getheader(name))
            self.end_headers()
            while True:
                chunk = resp.read1(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            conn.close()

    def send_json(self, status, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def translate_path(self, path):
        path_without_query = path.partition("?")[0]
        if path_without_query == "/" + STUDY_FIGURE:
            return str(Path(PROJECT) / STUDY_FIGURE)
        file = benchmark_file(path_without_query)
        if file:
            selected = latest_benchmark()
            if selected:
                base = selected["run"] if file.startswith("report") else selected["data"]
                if file in ("report-en.html", "report-en-details.html") and not all(
                        (Path(base) / name).is_file() for name in ("report-en.html", "report-en-details.html")):
                    file = file.replace("-en", "")
                return str(Path(base) / file)
        translation = EN_DOCUMENT.fullmatch(path_without_query)
        if translation:
            return str(DOCS / "en" / translation.group(1))
        return super().translate_path(path)

    def send_head(self):
        target = Path(self.translate_path(self.path)).resolve()
        if self.path.partition("?")[0] == "/" + STUDY_FIGURE:
            if target != Path(PROJECT).resolve() / STUDY_FIGURE:
                return self.send_error(404)
            return super().send_head()
        if benchmark_file(self.path.partition("?")[0]):
            selected = latest_benchmark()
            if not selected or target.parent not in {Path(selected["run"]), Path(selected["data"])}:
                return self.send_error(404)
            return super().send_head()
        if EN_DOCUMENT.fullmatch(self.path.partition("?")[0]):
            if target.parent != (DOCS / "en").resolve() or target.stem in DOCS_ONLY:
                return self.send_error(404)
            return super().send_head()
        if not target.is_relative_to(STATIC_ROOT):
            return self.send_error(404)
        parts = target.relative_to(STATIC_ROOT).parts
        simulation_files = {"simulation", "simulation/index.html", "simulation/app.css", "simulation/js/i18n.js", "simulation/js/catalog-en.js", "simulation/js/core.js", "simulation/js/scene.js", "simulation/js/charts.js", "simulation/js/browser-api.js", "simulation/js/wasm-worker.js", "simulation/js/ui.js", "simulation/wb.css", "simulation/js/wb.js", "simulation/js/wb-runs.js", "simulation/js/wb-evidence.js", "simulation/js/wb-compare.js"}
        if parts and parts[0] not in {"en", "dist"} and "/".join(parts) not in STATIC_PATHS | simulation_files:
            return self.send_error(404)
        return super().send_head()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        if len(args) >= 2 and "/api/docs/" in str(args[0]) and str(args[1]) == "304":
            return
        super().log_message(fmt, *args)

    def do_GET(self):
        if self.path.startswith("/simulation/api/"):
            return self.proxy("GET")
        if self.path.startswith("/api/reviews/"):
            return self.handle_reviews("GET")
        if not self.path.startswith("/api/"):
            return super().do_GET()
        if self.path == "/api/ping":
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "null")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        p = doc_path(self.path)
        if not p:
            return self.send_error(404)
        tag = etag(p)
        if self.headers.get("If-None-Match") == tag:
            self.send_response(304)
            self.send_header("ETag", tag)
            return self.end_headers()
        with open(p, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/markdown; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("ETag", tag)
        self.end_headers()
        self.wfile.write(data)

    def do_PUT(self):
        if self.path.startswith("/api/reviews/"):
            return self.handle_reviews("PUT")
        p = doc_path(self.path)
        if not p:
            return self.send_error(404)
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY:
            return self.send_error(413)
        data = self.rfile.read(length)
        data.decode("utf-8")
        expected = self.headers.get("If-Match")
        if expected and expected != etag(p):
            self.send_response(409)
            self.send_header("ETag", etag(p))
            return self.end_headers()
        tmp = p + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, p)  # Ghi qua tệp tạm để request khác không đọc phải nội dung chưa hoàn tất.
        self.send_response(204)
        self.send_header("ETag", etag(p))
        self.end_headers()

    def do_POST(self):
        if self.path.startswith("/simulation/api/"):
            return self.proxy("POST")
        if self.path.startswith("/api/reviews/"):
            return self.handle_reviews("POST")
        self.send_error(404)

    def handle_reviews(self, method):
        doc_id = self.path[len("/api/reviews/"):]
        if not DOC_ID.fullmatch(doc_id) or not doc_path("/api/docs/" + doc_id):
            return self.send_error(404)
        try:
            if method == "GET":
                result = read_reviews(PROJECT, doc_id)
            else:
                if self.headers.get_content_type() != "application/json":
                    raise ReviewError(415, "invalid_review")
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                except ValueError:
                    raise ReviewError(400, "invalid_review")
                if not 0 < length <= MAX_REVIEW_BODY:
                    raise ReviewError(413, "invalid_review")
                try:
                    payload = json.loads(self.rfile.read(length).decode("utf-8"))
                except (ValueError, UnicodeError):
                    raise ReviewError(400, "invalid_review")
                result = save_review(PROJECT, doc_id, payload, create=method == "POST")
            status = 200
        except ReviewError as error:
            status, result = error.status, error.data
        except (OSError, ValueError, KeyError) as error:
            self.log_error("File nhận xét: %s", error)
            status, result = 500, {"error": "review_store_unavailable"}
        data = json.dumps(result, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8770)
    args = ap.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=ROOT))
    print(f"web: http://127.0.0.1:{args.port}/")
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

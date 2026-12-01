#!/usr/bin/env python3
"""Server cục bộ nhẹ cho docs/final_report với autosave trực tiếp xuống index.html."""

import argparse
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX_FILE = ROOT / "index.html"
TMP_FILE = ROOT / ".index.html.tmp"
MAX_BODY = 5 * 1024 * 1024
_FILE_LOCK = threading.Lock()


def etag_for(path: Path) -> str:
    return str(path.stat().st_mtime_ns)


class FinalReportHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, format, *args):
        # Giữ log gọn, chỉ in lỗi thay vì mọi request health-check mỗi 2.5s
        if args and len(args) >= 2 and str(args[1]).startswith(("4", "5")):
            super().log_message(format, *args)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _origin_ok(self) -> bool:
        origin = self.headers.get("Origin")
        port = self.server.server_port
        return origin is None or origin in (f"http://127.0.0.1:{port}", f"http://localhost:{port}")

    def send_json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/health":
            with _FILE_LOCK:
                if not INDEX_FILE.is_file():
                    return self.send_json(404, {"ok": False, "error": "Không tìm thấy index.html"})
                st = INDEX_FILE.stat()
                return self.send_json(
                    200,
                    {
                        "ok": True,
                        "file": INDEX_FILE.name,
                        "etag": str(st.st_mtime_ns),
                        "bytes": st.st_size,
                    },
                )

        if path == "/api/report":
            with _FILE_LOCK:
                if not INDEX_FILE.is_file():
                    return self.send_json(404, {"ok": False, "error": "Không tìm thấy index.html"})
                html = INDEX_FILE.read_text(encoding="utf-8")
                etag = etag_for(INDEX_FILE)
            return self.send_json(200, {"ok": True, "etag": etag, "html": html})

        if path == f"/{TMP_FILE.name}":
            return self.send_json(403, {"error": "Không được phép truy cập"})

        super().do_GET()

    def do_PUT(self):
        path = self.path.split("?", 1)[0]
        if path != "/api/report":
            return self.send_json(404, {"error": "Endpoint không tồn tại"})

        if not self._origin_ok():
            return self.send_json(403, {"error": "Origin không được phép"})

        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self.send_json(400, {"error": "Content-Length không hợp lệ"})

        if length <= 0 or length > MAX_BODY:
            return self.send_json(413, {"error": "Kích thước yêu cầu vượt giới hạn"})

        raw_body = self.rfile.read(length)
        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return self.send_json(400, {"error": "JSON không hợp lệ"})

        if not isinstance(payload, dict):
            return self.send_json(400, {"error": "Payload phải là JSON object"})

        html = payload.get("html")
        if_match = payload.get("if_match")
        force = bool(payload.get("force", False))

        if not isinstance(html, str):
            return self.send_json(400, {"error": "Trường html phải là chuỗi"})

        normalized = html.lstrip().lower()
        if not normalized.startswith("<!doctype html>") or '<main id="document">' not in html:
            return self.send_json(400, {"error": "Nội dung HTML không đúng cấu trúc báo cáo"})

        encoded = html.encode("utf-8")
        with _FILE_LOCK:
            if not force and if_match and INDEX_FILE.is_file():
                current_etag = etag_for(INDEX_FILE)
                if str(if_match) != current_etag:
                    return self.send_json(
                        409,
                        {
                            "error": "File trên đĩa đã thay đổi từ bên ngoài",
                            "etag": current_etag,
                        },
                    )

            try:
                with open(TMP_FILE, "wb") as f:
                    f.write(encoded)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(TMP_FILE, INDEX_FILE)
            except Exception as exc:
                if TMP_FILE.exists():
                    TMP_FILE.unlink(missing_ok=True)
                return self.send_json(500, {"error": f"Không ghi được file: {exc}"})

            new_etag = etag_for(INDEX_FILE)

        return self.send_json(
            200,
            {
                "ok": True,
                "etag": new_etag,
                "bytes": len(encoded),
            },
        )


def create_server(host: str = "127.0.0.1", port: int = 8780) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), FinalReportHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="Chạy HTTP server autosave cho docs/final_report")
    parser.add_argument("--host", default="127.0.0.1", help="Địa chỉ bind (mặc định: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8780, help="Cổng phục vụ (mặc định: 8780)")
    args = parser.parse_args()

    server = create_server(host=args.host, port=args.port)
    actual_port = server.server_address[1]
    print(f"Final Report Server đang chạy tại: http://{args.host}:{actual_port}/")
    print(f"Autosave trực tiếp vào: {INDEX_FILE}")
    print("Nhấn Ctrl+C để dừng.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nĐã dừng server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

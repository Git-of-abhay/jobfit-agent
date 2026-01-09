from __future__ import annotations

import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from agent.core import generate_application_pack
from agent.pdf import make_text_pdf
from agent.storage import connect, get_profile, project_root, save_document, save_profile


ROOT = project_root()
APP_DIR = ROOT / "app"
MAX_REQUEST_BYTES = int(os.getenv("JOBFIT_MAX_REQUEST_BYTES", "1048576"))


def load_dotenv() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def db_path() -> str:
    return os.getenv("JOBFIT_DB", str(ROOT / "jobfit.db"))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = unquote(urlparse(self.path).path)
        if path.startswith("/api/profile/"):
            profile_id = path.rsplit("/", 1)[-1]
            with connect(db_path()) as conn:
                profile = get_profile(conn, profile_id)
            if not profile:
                self._json({"error": "Profile not found"}, status=404)
                return
            self._json({"profile": profile})
            return
        if path == "/":
            self._static(APP_DIR / "index.html")
            return
        self._static(APP_DIR / path.lstrip("/"))

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        payload = self._read_json()
        if path == "/api/profile":
            if not payload.get("resume", "").strip():
                self._json({"error": "Resume is required"}, status=400)
                return
            with connect(db_path()) as conn:
                profile_id = save_profile(conn, payload)
            self._json({"profileId": profile_id})
            return
        if path == "/api/analyze":
            profile_id = payload.get("profileId", "").strip()
            jd = payload.get("jd", "").strip()
            if not profile_id or not jd:
                self._json({"error": "profileId and jd are required"}, status=400)
                return
            with connect(db_path()) as conn:
                profile = get_profile(conn, profile_id)
                if not profile:
                    self._json({"error": "Profile not found"}, status=404)
                    return
                pack = generate_application_pack(profile, jd)
                doc_id = save_document(
                    conn,
                    profile_id,
                    pack["analysis"]["company"],
                    pack["analysis"]["role"],
                    pack["resume"],
                    pack["referralEmail"],
                )
            pack["documentId"] = doc_id
            self._json(pack)
            return
        if path == "/api/pdf":
            text = payload.get("text", "")
            title = payload.get("title", "Tailored Resume")
            pdf = make_text_pdf(title, text)
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", 'attachment; filename="tailored-resume.pdf"')
            self.send_header("Content-Length", str(len(pdf)))
            self.end_headers()
            self.wfile.write(pdf)
            return
        self._json({"error": "Not found"}, status=404)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length > MAX_REQUEST_BYTES:
            self._json({"error": "Request body is too large"}, status=413)
            return {}
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def _json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _static(self, file_path: Path) -> None:
        try:
            resolved = file_path.resolve()
            if APP_DIR not in resolved.parents and resolved != APP_DIR / "index.html":
                raise FileNotFoundError
            data = resolved.read_bytes()
        except FileNotFoundError:
            self._json({"error": "Not found"}, status=404)
            return
        content_type = mimetypes.guess_type(str(resolved))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt: str, *args) -> None:
        print(f"{self.address_string()} - {fmt % args}")


def main() -> None:
    load_dotenv()
    host = os.getenv("JOBFIT_HOST", "127.0.0.1")
    port = int(os.getenv("JOBFIT_PORT", "8765"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"JobFit Agent running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()

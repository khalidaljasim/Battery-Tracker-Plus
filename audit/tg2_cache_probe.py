"""Test a warm browser cache against isolated loopback responses, never an HA host."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread
from urllib.parse import urlsplit

from build_pair import ASSETS, identity
from playwright.sync_api import sync_playwright

WEB = Path(__file__).resolve().parents[1] / "www/bm7-console"
DATA = {n: (WEB / n).read_bytes() for n in ASSETS}
KEY = identity(DATA)
OLD = {"index.html": "?v=1&open=sync", "detail.html": "?v=4&entity=sensor.example"}
TYPES = {".mjs": "text/javascript", ".css": "text/css", ".html": "text/html"}
requests = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        name = url.path.removeprefix("/")
        if name == "host":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<title>Isolated test host</title>")
            return
        if name not in DATA:
            self.send_error(404)
            return
        requests.append(self.path)
        content = DATA[name] if url.query.startswith("v=" + KEY) else b"old"
        self.send_response(200)
        self.send_header("Content-Type", TYPES[Path(name).suffix])
        self.send_header("Cache-Control", "public, max-age=2678400")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, *args):
        pass


with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page()
        page.goto(f"http://127.0.0.1:{server.server_port}/host")

        def read(path):
            return page.evaluate(
                """async p=>{const r=await fetch(p);return [r.headers.get('Content-Type'),Array.from(new Uint8Array(await r.arrayBuffer()))]}""",
                path,
            )

        for name, expected in DATA.items():
            path = "/" + name + OLD.get(name, "")
            assert bytes(read(path)[1]) == b"old"
            assert bytes(read(path)[1]) == b"old"
            assert requests.count(path) == 1
            current = "/" + name + "?v=" + KEY
            mime, data = read(current)
            assert bytes(data) == expected and mime == TYPES[Path(name).suffix]
            assert requests.count(current) == 1
        browser.close()
        print("Chromium warm-cache isolation, MIME and byte comparison passed", KEY)
    finally:
        server.shutdown()

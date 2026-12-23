"""Static server for three/ + POST /save?name=... (writes under three/out or an allowed videos/<topic>/frames folder)."""
import http.server, socketserver, threading, urllib.parse
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

class H(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".glb": "model/gltf-binary", ".hdr": "application/octet-stream"}
    def __init__(s, *a, **k): super().__init__(*a, directory=str(ROOT), **k)
    def log_message(s, *a): pass
    def end_headers(s): s.send_header("Cache-Control", "no-store"); super().end_headers()
    def do_POST(s):
        name = urllib.parse.parse_qs(urllib.parse.urlparse(s.path).query)["name"][0]
        p = (ROOT / name).resolve()
        ok = p.suffix == ".png" and (p.is_relative_to(ROOT / "three" / "out") or (p.is_relative_to(ROOT / "videos") and "frames_three" in p.parts))
        data = s.rfile.read(int(s.headers["Content-Length"]))
        if ok:
            p.parent.mkdir(parents=True, exist_ok=True); q = p.with_suffix(".part"); q.write_bytes(data); q.replace(p)   # never a half-written frame
        s.send_response(200 if ok else 403); s.send_header("Content-Length", "0"); s.end_headers()

class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; request_queue_size = 256

def start(port=0):
    srv = S(("127.0.0.1", port), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv, srv.server_address[1]

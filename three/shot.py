"""python three/shot.py <topic> "<js expression>" ["<js>" ...] : open a topic page in headless Chrome (GPU) and run the expressions."""
import sys
from playwright.sync_api import sync_playwright
import serve
ARGS = ["--use-angle=d3d11", "--ignore-gpu-blocklist", "--enable-gpu", "--disable-background-timer-throttling"]
def page(p, port, topic, w=1080, h=1920):
    b = p.chromium.launch(channel="chrome", headless=True, args=ARGS); g = b.new_page(viewport={"width": w, "height": h})
    g.on("console", lambda m: print("[js]", m.text[:1500]) if m.type in ("error", "warning", "log") else None)
    g.set_default_timeout(300000); g.goto(f"http://127.0.0.1:{port}/three/index.html?topic={topic}")
    g.wait_for_function("window.ready||window.failed"); f = g.evaluate("window.failed")
    if f: raise SystemExit("page failed: " + f)
    return b, g
if __name__ == "__main__":
    srv, port = serve.start()
    with sync_playwright() as p:
        b, g = page(p, port, sys.argv[1])
        for js in sys.argv[2:]: print(js[:90], "->", g.evaluate(js))
        b.close()

#!/usr/bin/env python3
"""Live local copy: serves the dashboard and refreshes prices every 5 minutes.
    python3 scripts/serve.py      then open http://localhost:8765"""
import functools, http.server, os, subprocess, sys, threading, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def refresh():
    while True:
        time.sleep(300)
        subprocess.run([sys.executable, str(ROOT / "scripts" / "fetch_market.py")])

class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()
    def log_message(self, *a): pass

if __name__ == "__main__":
    threading.Thread(target=refresh, daemon=True).start()
    port = int(os.environ.get("PORT", 8765))
    print("Dashboard: http://localhost:%d" % port, flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Handler, directory=str(ROOT / "site"))).serve_forever()

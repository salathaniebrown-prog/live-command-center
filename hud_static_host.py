import os, gc
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.expanduser("~/live-command-center")

class LeanHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, must-revalidate")
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()
    def log_message(self, *args):
        return

if __name__ == "__main__":
    gc.collect()
    srv = ThreadingHTTPServer(("127.0.0.1", 8098), LeanHandler)
    srv.serve_forever()

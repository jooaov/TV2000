"""Local static server with private video streaming and HTTP byte ranges."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
import webbrowser
import threading
import sys
from midia_local import MEDIA, manifest, media_path, byte_range

ROOT = Path(__file__).resolve().parent / 'site'


class Handler(SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    media_dir = MEDIA

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def end_headers(self):
        self.send_header('Referrer-Policy', 'strict-origin-when-cross-origin')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('X-Content-Type-Options', 'nosniff')
        super().end_headers()

    def do_GET(self):
        if not self.private_route(False):
            super().do_GET()

    def do_HEAD(self):
        if not self.private_route(True):
            super().do_HEAD()

    def private_route(self, head):
        path = urlsplit(self.path).path
        if path == '/midia-local.json':
            payload = json.dumps(manifest(self.media_dir), ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            if not head:
                self.wfile.write(payload)
            return True
        if path == '/midia' or path.startswith('/midia/'):
            match = re.fullmatch(r'/midia/([A-Za-z0-9_-]{11})\.mp4', path)
            file = media_path(match.group(1), self.media_dir) if match else None
            if file is None:
                self.send_error(404)
                return True
            try:
                f = file.open('rb')
            except OSError:
                self.send_error(404)
                return True
            with f:
                import os
                size = os.fstat(f.fileno()).st_size
                requested = self.headers.get('Range')
                try:
                    start, end = byte_range(requested, size) if requested else (0, size - 1)
                except ValueError:
                    self.send_response(416)
                    self.send_header('Content-Range', f'bytes */{size}')
                    self.send_header('Content-Length', '0')
                    self.send_header('Accept-Ranges', 'bytes')
                    self.end_headers()
                    return True
                self.send_response(206 if requested else 200)
                self.send_header('Content-Type', 'video/mp4')
                self.send_header('Accept-Ranges', 'bytes')
                self.send_header('Content-Length', str(end - start + 1))
                if requested:
                    self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
                self.end_headers()
                if not head:
                    f.seek(start)
                    left = end - start + 1
                    try:
                        while left:
                            chunk = f.read(min(left, 256 * 1024))
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            left -= len(chunk)
                    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                        pass
            return True
        return False


def main():
    try:
        server = ThreadingHTTPServer(('127.0.0.1', 8765), Handler)
    except OSError as error:
        print('Porta 8765 indisponivel. Feche a versao anterior.', error)
        return 1
    url = 'http://127.0.0.1:8765/'
    print('TV2000 v0.5: ' + url + '\nCtrl+C para encerrar.', flush=True)
    print('Biblioteca local: ' + str(MEDIA), flush=True)
    if '--sem-navegador' not in sys.argv:
        threading.Timer(.25, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == '__main__':
    sys.exit(main())

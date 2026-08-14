#!/usr/bin/env python3
"""Static server with HTTP Range support (needed for video seeking)."""
import os, re, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

MIME = {
    '.mp4': 'video/mp4', '.webm': 'video/webm', '.mov': 'video/quicktime',
    '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.ogg': 'audio/ogg',
    '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png',
    '.gif': 'image/gif', '.svg': 'image/svg+xml', '.webp': 'image/webp',
    '.html': 'text/html', '.js': 'application/javascript',
    '.css': 'text/css', '.json': 'application/json',
}

class RangeHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Accept-Ranges', 'bytes')
        super().end_headers()

    def guess_type(self, path):
        ext = os.path.splitext(path)[1].lower()
        if ext in MIME:
            return MIME[ext]
        return super().guess_type(path)

    def send_head(self):
        path = self.translate_path(self.path)
        if not os.path.isfile(path):
            return super().send_head()
        ctype = self.guess_type(path)
        fsize = os.path.getsize(path)
        rng = self.headers.get('Range')
        if rng:
            m = re.match(r'bytes=(\d*)-(\d*)', rng)
            start = int(m.group(1)) if m.group(1) else 0
            end = int(m.group(2)) if m.group(2) else fsize - 1
            end = min(end, fsize - 1)
            self.send_response(206)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Range', f'bytes {start}-{end}/{fsize}')
            self.send_header('Content-Length', str(end - start + 1))
            self.end_headers()
            f = open(path, 'rb')
            f.seek(start)
            return self._wrap(f, end - start + 1)
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(fsize))
        self.end_headers()
        return open(path, 'rb')

    class _wrap:
        def __init__(self, f, n):
            self.f = f
            self.n = n
        def read(self, size=-1):
            if self.n <= 0:
                return b''
            if size < 0 or size > self.n:
                size = self.n
            data = self.f.read(size)
            self.n -= len(data)
            return data
        def close(self):
            self.f.close()

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(('0.0.0.0', port), RangeHandler)
    print(f'Serving on 0.0.0.0:{port} (with Range support)')
    server.serve_forever()

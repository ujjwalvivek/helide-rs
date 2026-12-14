#!/usr/bin/env python3
"""helide-web's helper server, behind tailscale serve's /assets: the page's fonts, icon and
manifest (what `python3 -m http.server` served before), plus POST /upload for images pasted on the
iPad. An upload is saved under ~/.local/share/helide-web/uploads and its absolute path comes back,
for the page to paste at the cursor (claude and opencode attach an image path pasted like that).

Listens on 127.0.0.1 only. Uploads need the X-Helide header, which another site's page can't send
without a CORS preflight this server never grants.
"""
import argparse, json, os, re, sys, time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

MAX = 25 * 1024 * 1024
KEEP = 7 * 24 * 3600
UPLOADS = os.path.join(os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share'), 'helide-web', 'uploads')


def clean(name):
    base = re.split(r'[\\/]', name or '')[-1].strip().lstrip('.')
    base = re.sub(r'[^A-Za-z0-9._-]', '-', base)[:64]
    return base or 'image.png'


class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        path, _, query = self.path.partition('?')
        if path.rstrip('/') != '/upload':
            return self.reply(404, {'error': 'not found'})
        if self.headers.get('X-Helide') != '1':
            return self.reply(403, {'error': 'missing X-Helide'})
        size = int(self.headers.get('Content-Length') or 0)
        if size <= 0:
            return self.reply(400, {'error': 'empty upload'})
        if size > MAX:
            return self.reply(413, {'error': 'larger than 25 MB'})
        params = dict(p.split('=', 1) for p in query.split('&') if '=' in p)
        from urllib.parse import unquote
        name = clean(unquote(params.get('name', '')))
        os.makedirs(UPLOADS, exist_ok=True)
        now = time.time()
        for old in os.listdir(UPLOADS):
            full = os.path.join(UPLOADS, old)
            try:
                if now - os.path.getmtime(full) > KEEP:
                    os.remove(full)
            except OSError:
                pass
        dest = os.path.join(UPLOADS, f'{int(now * 1000)}-{name}')
        body = self.rfile.read(size)
        with open(dest, 'wb') as f:
            f.write(body)
        self.reply(200, {'path': dest, 'size': len(body)})

    def reply(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=7689)
    ap.add_argument('--dir', required=True)
    a = ap.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', a.port), partial(Handler, directory=a.dir))
    server.serve_forever()


if __name__ == '__main__':
    main()

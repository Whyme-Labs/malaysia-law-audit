from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import argparse,json,hashlib
class Handler(SimpleHTTPRequestHandler):
    def do_POST(self):
        names={'hero','insert','edit','obs2023','obs2026','scoped','global','wrong','omit','repeat','proof','anchor','hold'}
        valid={f'/{kind}/{part}' for kind in ('recording','receipt') for part in (1,2,3)} | {f'/{kind}/{name}' for kind in ('state','geometry') for name in names}
        if self.path not in valid:
            self.send_error(404); return
        n=int(self.headers.get('Content-Length',0))
        if not 0<n<250_000_000: self.send_error(413);return
        data=self.rfile.read(n)
        if len(data)!=n:self.send_error(400);return
        _,kind,part=self.path.split('/')
        if kind in ('state','geometry'):
            Path('states').mkdir(exist_ok=True)
            path=Path('states')/(part+('.png' if kind=='state' else '.json'))
        else: path=Path(f'clip-{part}.webm' if kind=='recording' else f'clip-{part}-receipt.json')
        if kind=='receipt':
            obj=json.loads(data)
            if not obj.get('actions'):self.send_error(400);return
        path.write_bytes(data)
        self.send_response(200);self.end_headers()
        self.wfile.write(json.dumps({'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}).encode())
p=argparse.ArgumentParser()
p.add_argument('--port',type=int,default=4173)
p.add_argument('--host',default='127.0.0.1')
p.add_argument('--strictPort',action='store_true')
a=p.parse_args()
ThreadingHTTPServer((a.host,a.port),Handler).serve_forever()

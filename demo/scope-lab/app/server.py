from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import argparse
p=argparse.ArgumentParser()
p.add_argument('--port',type=int,default=4173)
p.add_argument('--host',default='127.0.0.1')
p.add_argument("--strictPort",action="store_true")
a=p.parse_args()
ThreadingHTTPServer((a.host,a.port),SimpleHTTPRequestHandler).serve_forever()

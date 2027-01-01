"""The site on this computer:  python tools/serve.py [port [folder of other data]]
The page "About" comes from site-data/about.md itself, so a change in that file is there on the next reload. The published site has the copy that stamp.mjs puts into docs/."""
import http.server, socket, sys
from functools import partial
from pathlib import Path
R = Path(__file__).resolve().parent.parent

class Site(http.server.SimpleHTTPRequestHandler):
    data = None
    def translate_path(self, path):
        if self.data and path.startswith('/data/'): return str(R / self.data / path.split('?')[0][6:])
        return str(R / 'site-data/about.md') if path.split('?')[0] == '/about.md' else super().translate_path(path)

class Server(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6      # "localhost" is ::1 first, 127.0.0.1 after it
    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0); super().server_bind()

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8948; Site.data = sys.argv[2] if len(sys.argv) > 2 else None; print(f'http://localhost:{port}', flush=True); Server(('::', port), partial(Site, directory=str(R / 'docs'))).serve_forever()

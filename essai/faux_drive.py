"""Un petit Google Drive de théâtre, pour jouer l'appli sans vrai compte."""
import json, re, subprocess, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
G = 10**9; LOG = []; B = 'http://10.0.2.2:8099'
F = ['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi']
subprocess.run([*F, '-i', 'testsrc2=s=1280x720:d=30', '-f', 'lavfi', '-i', 'sine=d=30', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-shortest', 'd.mp4'], check=True)
subprocess.run([*F, '-i', 'sine=d=30', '-c:a', 'aac', 'd.m4a'], check=True)
subprocess.run([*F, '-i', 'mandelbrot=s=1600x1200', '-frames:v', '1', 'd.jpg'], check=True)
def f(i, n, m, s, p, **x): return dict(id=i, name=n, mimeType=m, quotaBytesUsed=str(int(s * G)), modifiedTime='2026-08-06T10:00:00.000Z', createdTime='2026-08-06T10:00:00.000Z', parents=[p], hasThumbnail=True, thumbnailLink=f'{B}/t/{i}=s220', shared=False, trashed=False) | x
D = {x['id']: x for x in [f('conference', 'Conférence.mp4', 'video/mp4', 9.2, 'dossier2', shared=True, videoMediaMetadata={'durationMillis': '30000'}), f('support12', 'Support.pdf', 'application/pdf', 1.2, 'dossier1'),
    f('archive12', 'Archive.zip', 'application/zip', 2.2, 'racine', hasThumbnail=False, thumbnailLink=''), f('entretien', 'Entretien.m4a', 'audio/mp4', .3, 'racine'), f('vieux1234', 'Vieux.mp4', 'video/mp4', 1.1, 'racine', trashed=True)]
    + [f(f'photo{n:04}', f'IMG {n}.jpg', 'image/jpeg', .02, 'dossier1') for n in range(1500)]}
DIRS = [dict(id='dossier1', name='Cours', parents=['racine']), dict(id='dossier2', name='Vidéos du cours', parents=['dossier1'])]
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def out(self, code, b, t='application/json', **h):
        if isinstance(b, dict): b = json.dumps(b).encode()
        self.send_response(code); self.send_header('Content-Type', t); self.send_header('Content-Length', str(len(b)))
        for k, v in h.items(): self.send_header(k.replace('_', '-'), v)
        self.end_headers()
        try: self.wfile.write(b)
        except OSError: pass
    def go(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query)); body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        if self.command != 'GET' or q.get('alt'): LOG.append(f"{self.command} {u.path} {q.get('alt', '')} {body.decode()} {self.headers.get('Range', '')}")
        if self.headers.get('Authorization') != 'Bearer essai': LOG.append('SANS JETON ' + self.path); return self.out(401, {'error': 'jeton'})
        p = u.path.removeprefix('/drive/v3')
        if p.startswith('/t/'): return self.out(200, open('d.jpg', 'rb').read(), 'image/jpeg')
        if p == '/about': return self.out(200, dict(user=dict(emailAddress='essai@exemple.fr'), storageQuota=dict(limit=str(100 * G), usage=str(64 * G), usageInDrive=str(44 * G))))
        if p == '/files':
            if "mimeType = " in q['q']: return self.out(200, dict(files=DIRS))
            a = sorted([x for x in D.values() if x['trashed'] == q['q'].endswith('true')], key=lambda x: -int(x['quotaBytesUsed'])); s = int(q.get('pageToken', 0)); n = int(q['pageSize'])
            return self.out(200, dict(files=a[s:s + n]) | (dict(nextPageToken=str(s + n)) if s + n < len(a) else {}))
        i = p.split('/')[-1]
        if i not in D: return self.out(404, {'error': 'absent'})
        if self.command == 'DELETE': del D[i]; return self.out(204, b'')
        if self.command == 'PATCH': D[i].update(json.loads(body)); return self.out(200, D[i])
        if q.get('alt') != 'media': return self.out(200, D[i])
        d = open('essai/guide.pdf' if 'pdf' in D[i]['mimeType'] else 'd.m4a' if 'audio' in D[i]['mimeType'] else 'd.mp4', 'rb').read(); r = re.match(r'bytes=(\d+)-(\d*)', self.headers.get('Range') or '')
        if not r: return self.out(200, d, D[i]['mimeType'], Accept_Ranges='bytes')
        a = int(r[1]); z = int(r[2] or len(d) - 1)
        self.out(206, d[a:z + 1], D[i]['mimeType'], Accept_Ranges='bytes', Content_Range=f'bytes {a}-{z}/{len(d)}')
    do_GET = do_PATCH = do_DELETE = do_POST = go
def start(): threading.Thread(target=ThreadingHTTPServer(('0.0.0.0', 8099), H).serve_forever, daemon=True).start()

"""Tests de non-régression de la page. Un test par évolution ou correction, avec sa version : on n'en retire jamais sans le dire dans CHANGELOG.md.
Lancer : pip install playwright pillow && playwright install chromium && python3 tests/non_regression.py"""
import io, json, pathlib, re, sys, time
from PIL import Image
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent; A = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else R / 'app/src/main/assets'; G = 10**9
b = io.BytesIO(); Image.effect_mandelbrot((1200, 900), (-2, -1.2, 1, 1.2), 60).convert('RGB').save(b, 'JPEG'); JPG = b.getvalue()
now = int(time.time() * 1000)
def f(i, n, s, k, p='DCIM/Camera/', d=0): return dict(id=i, name=n, size=int(s * G), date=now, added=now - 9 * 864 * 10**5, kind=k, path=p, dur=d)
FILES = [f(1, 'Film.mp4', 8, 'video', d=90), f(2, 'Balade.mp4', 2, 'video', d=60), f(6, 'note.m4a', .4, 'audio', 'Recordings/'), f(7, 'Guide.pdf', 3, 'doc', 'Download/'), f(8, 'Secret.pdf', 2, 'doc', 'Download/'), f(9, 'Archive.zip', 1, 'doc', 'Download/')] + [f(100 + i, f'IMG_{i}.jpg', .05 - i * .0002, 'photo') for i in range(150)]
MOCK = '''window.LOG=[];window.Etbim=new Proxy({state:()=>JSON.stringify({version:'0',pin:true,files:true,apps:true}),act:(n,op,id,name)=>{LOG.push([op,id,name]);setTimeout(()=>app.res(n,'',op=='rename'?name+'.jpg':''),20)}},{get:(t,k)=>t[k]||((...a)=>{LOG.push([k,...a])})})'''
TESTS = []
def test(v, quoi): return lambda fn: TESTS.append((v, quoi, fn))

class Page:
    def __init__(s, br):
        s.p = p = br.new_page(viewport=dict(width=412, height=840), has_touch=True); s.err = []; s.urls = []; p.on('pageerror', lambda e: s.err.append(str(e)))
        p.route('**/*', s.route); p.add_init_script(MOCK); p.goto('https://appassets.androidplatform.net/index.html'); p.wait_for_function("document.querySelectorAll('#tiles button').length>2", timeout=9000); p.wait_for_timeout(300); s.c = p.context.new_cdp_session(p)
    def route(s, r):
        u = r.request.url.split('androidplatform.net')[-1].split('?')[0].split('#')[0]; s.urls.append(u)
        if u == '/index.html': return r.fulfill(path=A / 'index.html', content_type='text/html')
        if u.startswith('/fonts'): return r.fulfill(path=str(A) + u)
        if u == '/api/scan': return r.fulfill(json=dict(files=FILES, trash=[], total=128 * G, free=11 * G))
        if u == '/api/apps': return r.fulfill(json=[dict(pkg='a.b', name='Jeu', code=2 * G, data=G, cache=0)])
        if u == '/api/pdf/8': return r.fulfill(status=500, body='Ce PDF est protégé par un mot de passe.')
        if u.startswith('/api/pdf/'): return r.fulfill(json=dict(pages=[[595, 842]] * 12))
        if u.startswith(('/thumb', '/photo', '/page', '/big')): return r.fulfill(body=JPG, content_type='image/jpeg')
        return r.fulfill(status=404)
    def w(s, ms=600): s.p.wait_for_timeout(ms)
    def t(s, q): return s.p.inner_text(q)
    def js(s, x): return s.p.evaluate(x)
    def sort(s, kind): s.p.click(f'[aria-label^="{kind}"]'); s.w(); s.p.click('#sort'); s.w(800)
    def fing(s, t, pts): s.c.send('Input.dispatchTouchEvent', dict(type=t, touchPoints=[dict(x=x, y=y, id=n) for n, (x, y) in enumerate(pts)]))
    def one(s, x, y, X, Y):
        s.fing('touchStart', [(x, y)])
        for m in range(1, 9): s.fing('touchMove', [(x + (X - x) * m / 8, y + (Y - y) * m / 8)]); s.w(16)
        s.fing('touchEnd', []); s.w(800)
    def two(s, a, z, x=200, y=350):
        s.fing('touchStart', [(x - a, y)]); s.fing('touchStart', [(x - a, y), (x + a, y)])
        for m in range(1, 11): d = a + (z - a) * m / 10; s.fing('touchMove', [(x - d, y), (x + d, y)]); s.w(16)
        s.fing('touchEnd', [(x - z, y)]); s.fing('touchEnd', []); s.w()
    def zoom(s): return s.js("+((document.querySelector('#media>img').style.transform.match(/scale\\(([\\d.]+)/)||[0,1])[1])")
    def z(s): return s.js("+document.querySelector('.pages').style.getPropertyValue('--z')||1")
    acts = lambda s: [x for x in s.js('LOG') if x[0] in ('trash', 'rename', 'delete', 'open')]

@test('0.1.1', 'jeter envoie à la corbeille, garder ne touche à rien')
def _(s):
    s.sort('Photos'); s.p.click('#keep'); s.w(900); assert s.acts() == []; n = s.t('#name'); s.p.click('#toss'); s.w(900); assert s.acts()[0][0] == 'trash'; assert s.t('#name') != n
@test('0.1.2', 'à gauche on jette, à droite on garde')
def _(s):
    s.sort('Photos'); s.one(300, 350, 90, 355); assert [a[0] for a in s.acts()] == ['trash']; s.one(90, 350, 320, 355); assert len(s.acts()) == 1 and s.js("Object.values(JSON.parse(localStorage.etbim).dec).includes('keep')")
@test('0.1.6', 'renommer ne montre que le nom, sans l’extension')
def _(s): s.sort('Photos'); s.p.click('#nom'); s.w(300); assert s.p.input_value('#ren input') == 'IMG_0'
@test('0.1.7', 'une catégorie pleine défile, et aucun carré n’est écrasé')
def _(s):
    s.p.click('[aria-label^="Photos"]'); s.w(); assert s.js("[...document.querySelectorAll('.sc')].some(e=>e.offsetParent&&e.scrollHeight>e.clientHeight*1.5)"); assert s.js("Math.min(...[...document.querySelectorAll('#tiles button')].map(b=>Math.min(b.offsetWidth,b.offsetHeight)))") >= 40
@test('0.1.8', 'tirer vers le bas referme')
def _(s): s.sort('Photos'); s.one(200, 250, 205, 520); assert s.p.locator('#view').is_hidden()
@test('0.1.20', 'un son montre la note de musique et sa commande de lecture')
def _(s): s.sort('Audio'); assert s.p.locator('.snd .note').is_visible() and s.p.locator('#play').is_visible() and s.t('.fmt') == 'M4A'
@test('0.1.22', 'l’icône a deux yeux et un sourire, en couleur et en version à thème')
def _(s):
    r = R / 'app/src/main/res'; x = (r / 'drawable/ic_fg.xml').read_text(); assert x.count('#FFFFFF"') == 2 and x.count('#2B2350"') == 3 and 'monochrome' in (r / 'mipmap-anydpi/ic_launcher.xml').read_text()
@test('0.1.23', 'un PDF se lit et défile dans l’appli, sans rien ouvrir ailleurs')
def _(s):
    s.sort('Documents'); assert s.t('.pnum') == '1 / 12' and s.p.locator('.pages img').count(); s.one(200, 550, 200, 200); s.w(); assert s.js("document.querySelector('.pages').scrollTop") > 100 and s.p.locator('#view').is_visible() and s.acts() == []
@test('0.1.23', 'un PDF protégé le dit et propose une autre appli')
def _(s): s.sort('Documents'); s.p.click('#keep'); s.w(900); assert 'mot de passe' in s.t('.msg') and 'autre appli' in s.t('.msg')
@test('0.1.24', 'deux doigts agrandissent une image, un doigt la déplace sans trier')
def _(s):
    s.sort('Photos'); n = s.t('#name'); s.two(40, 120); assert 2.5 < s.zoom() < 3.5, s.zoom(); assert any(u.startswith('/big/') for u in s.urls); s.one(300, 350, 100, 350); s.one(200, 200, 200, 520); assert s.t('#name') == n and s.p.locator('#view').is_visible() and s.acts() == []
    s.two(120, 30); assert s.zoom() == 1; s.one(90, 350, 320, 355); assert s.t('#name') != n and s.zoom() == 1
@test('0.1.24', 'deux doigts agrandissent un PDF, puis le réduisent')
def _(s): s.sort('Documents'); n = s.t('#name'); s.two(40, 100); assert 2 < s.z() < 3; s.one(300, 350, 100, 350); assert s.t('#name') == n; s.two(120, 20); assert s.z() == 1
def jour(s, go, **x): # une journée déjà commencée, puis on relance la page
    s.p.evaluate("([g,x])=>{const d=new Date(),k=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');localStorage.etbim=JSON.stringify({log:{[k]:g*1e9},nb:3,seen:3+10*Math.floor(g),...x})}", [go, x])
    s.p.reload(); s.p.wait_for_function("document.querySelectorAll('#tiles button').length>2"); s.w(300)
parc = lambda s: s.p.locator('#way').is_visible()
@test('0.1.25', 'passer un Go ouvre le parcours, Gigo compte chaque Go, puis le tri revient tout seul')
def _(s):
    s.sort('Vidéos'); s.js("window.SEEN=[];new MutationObserver(()=>{const b=document.querySelector('.say');b&&SEEN.at(-1)!==b.textContent&&SEEN.push(b.textContent)}).observe(document.body,{subtree:true,childList:true,characterData:true})")
    s.p.click('#toss'); s.w(700); assert parc(s) and '8 Go' in s.t('#way h1'); s.p.wait_for_selector('#view:visible', timeout=9000); assert s.js('SEEN') == [f'{i} Go' for i in range(9)], s.js('SEEN'); assert s.t('#name') == 'Balade.mp4'
@test('0.1.25', 'sans passer de Go, le parcours ne s’ouvre pas')
def _(s): s.sort('Photos'); s.p.click('#toss'); s.w(900); assert not parc(s); s.p.click('#toss'); s.w(900); assert not parc(s)
@test('0.1.25', 'un petit fichier qui fait passer le Go suffit, et Gigo part du dernier Go')
def _(s): jour(s, 2.97); s.sort('Photos'); s.p.click('#toss'); s.w(500); assert parc(s) and s.t('.say') == '2 Go'; s.w(1100); assert s.t('.say') == '3 Go'
@test('0.1.25', 'un très gros ménage reste court')
def _(s):
    FILES[0]['size'] = 60 * G
    try: s.p.reload(); s.w(1500); s.sort('Vidéos'); t = time.time(); s.p.click('#toss'); s.w(500); assert parc(s); s.p.wait_for_selector('#view:visible', timeout=12000); assert time.time() - t < 7.5, time.time() - t
    finally: FILES[0]['size'] = 8 * G
@test('0.1.25', 'un seul appui ramène au tri, et le suivant trop rapide ne jette rien')
def _(s):
    s.sort('Vidéos'); s.p.click('#toss'); s.w(900); s.p.click('#ynext'); s.js("document.getElementById('toss').click()"); s.w(300); assert len(s.acts()) == 1 and s.t('#name') == 'Balade.mp4'; s.w(500); s.p.click('#toss'); s.w(600); assert len(s.acts()) == 2
@test('0.1.25', 'Annuler marche pendant le parcours et après, et le Go annulé n’est pas refêté')
def _(s):
    s.sort('Vidéos'); s.p.click('#toss'); s.w(900); s.p.click('#tu'); s.w(800); assert not parc(s) and s.t('#name') == 'Film.mp4' and s.js("LOG.filter(x=>x[0]=='restore').length") == 1
    s.w(600); s.p.click('#toss'); s.w(900); assert not parc(s); s.w(300); s.p.click('#toss'); s.w(900); assert parc(s); s.p.click('#trail', position=dict(x=30, y=300)); s.w(400); assert 'Balade' in s.t('#tt'); s.p.click('#tu'); s.w(800); assert s.t('#name') == 'Balade.mp4'
@test('0.1.25', 'animations réduites : page fixe, retour par le bouton')
def _(s): s.p.emulate_media(reduced_motion='reduce'); s.sort('Vidéos'); s.p.click('#toss'); s.w(3500); assert parc(s) and s.t('.say') == '8 Go'; s.p.evaluate('app.back()'); s.w(500); assert s.p.locator('#view').is_visible()
@test('0.1.25', 'ouvert à la main, le parcours reste ouvert et garde son titre')
def _(s): jour(s, 1.5); s.p.click('#walk'); s.w(4500); assert parc(s) and s.t('#way h1') == 'Ton parcours' and s.p.locator('#ynext').is_hidden(); s.p.click('#yclose'); s.w(400); assert s.p.locator('#map').is_visible()
@test('0.1.24', 'le journal annonce la version en tête, avec sa date et ce qui change')
def _(s): assert re.search(r'^## \d+\.\d+\.\d+ - \d{4}-\d\d-\d\d\n+- ', (R / 'CHANGELOG.md').read_text(), re.M)

bad = 0
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for v, quoi, fn in TESTS:
        s = None
        try: s = Page(br); fn(s); assert not s.err, s.err; print('OK   ', v, quoi)
        except Exception as e: bad += 1; print('ÉCHEC', v, quoi, '|', type(e).__name__, str(e)[:200])
        finally: s and s.p.close()
print(f'{len(TESTS) - bad} sur {len(TESTS)}'); sys.exit(bool(bad))

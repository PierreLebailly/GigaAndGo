"""Tests de non-régression de la page. Un test par évolution ou correction, avec sa version : on n'en retire jamais sans le dire dans CHANGELOG.md.
Lancer : pip install playwright pillow && playwright install chromium && python3 tests/non_regression.py"""
import contextlib, io, json, pathlib, re, sys, time
from PIL import Image
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent; A = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else R / 'app/src/main/assets'; G = 10**9
b = io.BytesIO(); Image.effect_mandelbrot((1200, 900), (-2, -1.2, 1, 1.2), 60).convert('RGB').save(b, 'JPEG'); JPG = b.getvalue()
now = int(time.time() * 1000); TRASH = []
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
        if u == '/journal': return r.fulfill(path=R / 'CHANGELOG.md', content_type='text/plain; charset=utf-8')
        if u == '/index.html': return r.fulfill(path=A / 'index.html', content_type='text/html')
        if u.startswith('/fonts'): return r.fulfill(path=str(A) + u)
        if u == '/api/scan': return r.fulfill(json=dict(files=FILES, trash=TRASH, total=128 * G, free=11 * G))
        if u == '/api/apps': return r.fulfill(json=getattr(s, 'applis', None) or [dict(pkg='a.b', name='Jeu', code=2 * G, data=G, cache=0)])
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
@contextlib.contextmanager
def jetes(s, *l): # la corbeille contient déjà ces fichiers
    TRASH.extend({**x, 'exp': now + 20 * 864 * 10**5} for x in l)
    try: s.p.reload(); s.p.wait_for_function("document.querySelectorAll('#tiles button').length>2"); s.w(300); yield
    finally: TRASH.clear()
def broyer(s): s.p.click('#bin'); s.w(600); s.p.click('#empty'); s.w(300); s.p.click('#shred')
FILM = f(901, 'Vieux film.mp4', 8, 'video', d=60)
SUIVI = "window.SEEN=[];new MutationObserver(()=>{const b=document.querySelector('#way .say');b&&SEEN.at(-1)!==b.textContent&&SEEN.push(b.textContent)}).observe(document.body,{subtree:true,childList:true,characterData:true})"
@test('0.1.25', 'broyer un Go ouvre le parcours, Gigo compte chaque Go, puis l’accueil revient tout seul')
def _(s):
    with jetes(s, FILM):
        s.js(SUIVI); broyer(s); s.p.wait_for_selector('#way:visible', timeout=6000); assert '8 Go' in s.t('#way h1'); s.p.wait_for_selector('#map:visible', timeout=9000); assert s.js('SEEN') == [f'{i} Go' for i in range(9)], s.js('SEEN'); assert '8 Go gagnés pour de vrai' in s.t('#tt')
@test('0.1.25', 'broyer moins d’un Go n’ouvre pas « Ton parcours »')
def _(s):
    with jetes(s, f(902, 'a.jpg', .3, 'photo')): broyer(s); s.w(2600); assert not parc(s) and s.p.locator('#map').is_visible() and '+300 Mo' in s.t('#gt')
@test('0.1.25', 'un petit fichier broyé qui fait passer le Go suffit, et Gigo part du dernier Go')
def _(s):
    with jetes(s, f(903, 'a.jpg', .1, 'photo')): jour(s, 2.97, real=1); s.js(SUIVI); broyer(s); s.p.wait_for_selector('#way:visible', timeout=6000); s.w(1500); assert s.js('SEEN') == ['2 Go', '3 Go'], s.js('SEEN')
@test('0.1.25', 'un très gros ménage reste court')
def _(s):
    with jetes(s, {**FILM, 'size': 60 * G}): broyer(s); t = time.time(); s.p.wait_for_selector('#way:visible', timeout=6000); s.p.wait_for_selector('#map:visible', timeout=9000); assert time.time() - t < 9.5, time.time() - t
@test('0.1.27', 'jeter 8 Go laisse au tri : le parcours ne s’ouvre plus à ce moment-là')
def _(s): s.sort('Vidéos'); s.p.click('#toss'); s.w(900); assert s.t('#name') == 'Balade.mp4' and not parc(s)
@test('0.1.25', 'animations réduites : page fixe, retour par le bouton')
def _(s):
    with jetes(s, FILM): s.p.emulate_media(reduced_motion='reduce'); broyer(s); s.w(3500); assert parc(s) and s.t('.say') == '8 Go'; s.p.evaluate('app.back()'); s.w(500); assert s.p.locator('#map').is_visible()
@test('0.1.25', 'ouvert à la main, le parcours reste ouvert et garde son titre')
def _(s): jour(s, 1.5); s.p.click('#walk'); s.w(4500); assert parc(s) and s.t('#way h1') == 'Ton parcours' and s.p.locator('#ynext').is_hidden(); s.p.click('#yclose'); s.w(400); assert s.p.locator('#map').is_visible()
def neuf(i, n, g, k='video'): return {**f(i, n, g, k, 'Download/', 60), 'added': int(time.time() * 1000) + i}
@contextlib.contextmanager
def recus(s, *l): # le téléphone vient de recevoir ces fichiers
    FILES.extend(l)
    try: s.p.reload(); s.p.wait_for_function("document.querySelectorAll('#tiles button').length>2"); s.w(300); yield
    finally: del FILES[-len(l):]
sacs = lambda s: [x.get_attribute('aria-label') for x in s.p.locator('.bag').all()]
dernier = lambda s, k: s.js(f"JSON.parse(LOG.filter(x=>x[0]=='{k}').at(-1)[1])")
@test('0.1.26', 'sans fichier neuf, aucune valise : les vieux fichiers ne comptent pas')
def _(s): assert s.p.locator('#bagn').is_hidden(); s.p.click('#walk'); s.w(); assert sacs(s) == []
@test('0.1.26', 'chaque Go reçu fait une valise, un gros film n’en fait qu’une, moins d’un Go attend')
def _(s):
    with recus(s, neuf(501, 'a.mp4', .6), neuf(502, 'b.mp4', .6), neuf(503, 'Long film.mp4', 2.5), neuf(504, 'c.jpg', .3, 'photo')):
        assert s.t('#bagn').strip() == '2'; s.p.click('#walk'); s.w(1400); assert sacs(s) == ['Valise, 1,2 Go, 2 fichiers à trier', 'Valise, 2,5 Go, 1 fichier à trier'], sacs(s); assert '2 valises à trier' in s.t('#ys'); r = dernier(s, 'recap'); assert r['bags'] == 2 and r['files'] == 3 and r['looseN'] == 1, r
@test('0.1.26', 'trois valises au plus, la dernière prend la suite')
def _(s):
    with recus(s, *[neuf(510 + i, f'v{i}.mp4', 1.1) for i in range(5)]): s.p.click('#walk'); s.w(1400); assert len(sacs(s)) == 3 and '3 fichiers' in sacs(s)[2]
@test('0.1.26', 'on trie une valise du plus lourd au plus léger, on s’arrête, on reprend, et le bilan dit ce qui part et ce qui reste')
def _(s):
    with recus(s, neuf(520, 'petit.jpg', .4, 'photo'), neuf(521, 'grand.jpg', .7, 'photo')):
        s.p.click('#walk'); s.w(1400); s.p.click('.bag'); s.w(700); assert s.t('#name') == 'grand.jpg' and s.t('#pos') == 'Valise : 1 sur 2, encore 1,1 Go', s.t('#pos'); s.p.click('#keep'); s.w(800); assert s.t('#name') == 'petit.jpg' and '2 sur 2' in s.t('#pos')
        s.js('app.back()'); s.w(700); assert s.t('#title') == 'Ta valise'; s.js('app.back()'); s.w(1300); assert sacs(s) == ['Valise, 400 Mo, 1 fichier à trier'], sacs(s); s.p.click('.bag'); s.w(700); s.p.click('#toss'); s.w(900)
        assert parc(s) and s.t('#tt') == 'Valise triée : 400 Mo à broyer, 700 Mo gardés' and sacs(s) == []; s.p.click('#tu'); s.w(800); assert s.t('#name') == 'petit.jpg'; s.js('app.back();app.back()'); s.w(1200); assert len(sacs(s)) == 1
@test('0.1.26', '« Tout garder » trie la valise sans rien jeter')
def _(s):
    with recus(s, neuf(530, 'a.jpg', .6, 'photo'), neuf(531, 'b.jpg', .6, 'photo')):
        s.p.click('#walk'); s.w(1400); s.p.click('.bag'); s.w(700); s.js('app.back()'); s.w(700); s.p.click('#all'); s.w(700); assert parc(s) and s.t('#tt') == 'Valise triée : 1,2 Go gardés' and s.acts() == [] and sacs(s) == []
        assert s.p.locator('#ask').is_visible(); s.p.click('#eno'); s.w(300); assert s.js("LOG.filter(x=>x[0]=='evening').at(-1)[1]") == '' and s.p.locator('#ask').is_hidden()
@test('0.1.26', 'le menu allume l’alerte du soir et règle son heure')
def _(s):
    s.p.click('#menu'); assert s.p.locator('#eat').is_hidden(); s.p.click('#eon'); s.w(200); assert s.js("LOG.filter(x=>x[0]=='evening').at(-1)[1]") == '20:00'; s.p.fill('#eat', '21:15'); s.p.dispatch_event('#eat', 'change'); s.w(200); assert s.js("LOG.filter(x=>x[0]=='evening').at(-1)[1]") == '21:15'
    s.js('app.eve(false)'); s.w(200); assert not s.p.is_checked('#eon') and 'bloque' in s.t('#tt')
@test('0.1.26', 'l’alerte ouvre le parcours, devant les valises')
def _(s):
    with recus(s, neuf(540, 'a.mp4', 1.2)): s.js("app.kind('valise')"); s.w(1300); assert parc(s) and len(sacs(s)) == 1; s.js('app.back()'); s.w(400); assert s.p.locator('#map').is_visible()
etapes = lambda s: [x.get_attribute('aria-label') for x in s.p.locator('.junk').all()]
TAS = [FILM, f(911, 'Anniversaire.mp4', 2, 'video', d=60), f(912, 'Photo.jpg', .4, 'photo')]
@test('0.1.27', 'jeter promet, seul le broyeur fait gagner')
def _(s):
    s.sort('Vidéos'); s.p.click('#toss'); s.w(1200); assert '8 Go à broyer' in s.t('#tt'); s.js('app.back();app.back()'); s.w(900); assert '+0 Go' in s.t('#gt') and '8 Go à libérer' in s.t('#bin') and s.t('#wc') == '1', s.t('#wc')
    broyer(s); s.p.wait_for_selector('#way:visible', timeout=6000); s.js('app.back()'); s.w(700); assert '+8 Go' in s.t('#gt') and s.t('#bin') == 'Corbeille vide' and s.t('#wc') == '81'
@test('0.1.27', 'les fichiers jetés sont sur le chemin, le plus lourd près de Gigo et de ses ciseaux')
def _(s):
    with jetes(s, *TAS): s.p.click('#bin'); s.w(700); assert s.t('#tt1') == 'Tu pourras gagner\n10,4 Go (soit 8,13 €)' and s.js("(e=>e.scrollWidth<=e.clientWidth)(document.getElementById('tt1'))"); q = [s.p.locator(x).bounding_box()['height'] for x in ('#cut .snip', '#cut .bot')]; assert q[0] > q[1] * 1.5, q; assert [x.split(',')[0] for x in etapes(s)] == ['Photo.jpg', 'Anniversaire.mp4', 'Vieux film.mp4'] and s.p.locator('#cut .snip').is_visible()
@test('0.1.27', 'sauver un fichier : Gigo recule et pleure, la promesse baisse partout, on peut le remettre')
def _(s):
    with jetes(s, *TAS):
        s.p.click('#bin'); s.w(700); s.p.click('[aria-label^="Anniversaire"]'); s.w(300); assert s.t('#sel b') == 'Anniversaire.mp4'; s.p.click('#save1'); s.w(500); assert s.p.locator('#cut .bot.sad .tears').is_visible() and s.js("LOG.filter(x=>x[0]=='restore').length") == 1
        assert '8,4 Go' in s.t('#tt1') and s.t('#empty') == 'Broyer 8,4 Go' and '2 fichiers' in s.t('#tsub') and 'Sauvé' in s.t('#tt'); s.w(1700); assert s.p.locator('#cut .bot.sad').count() == 0
        s.p.click('#tu'); s.w(500); assert '10,4 Go' in s.t('#tt1'); s.js('app.back()'); s.w(700); assert '+0 Go' in s.t('#gt')
@test('0.1.27', 'la liste simple récupère aussi, et l’appli retient ce choix')
def _(s):
    with jetes(s, *TAS): s.p.click('#bin'); s.w(500); s.p.click('#bl'); s.w(300); assert s.p.locator('#items .it').count() == 3 and s.p.locator('#cut').is_hidden(); s.p.click('[aria-label="Récupérer Photo.jpg"]'); s.w(500); assert s.p.locator('#items .it').count() == 2; s.js('app.back()'); s.w(700); s.p.click('#bin'); s.w(500); assert s.p.locator('#items').is_visible()
@test('0.1.27', 'corbeille pleine : douze étapes, le reste groupé ouvre la liste entière')
def _(s):
    with jetes(s, *[f(920 + i, f'p{i}.jpg', .1 + i / 1000, 'photo') for i in range(300)]): s.p.click('#bin'); s.w(800); assert len(etapes(s)) == 13 and '288 autres' in etapes(s)[0]; s.js("document.querySelector('.more1').click()"); s.w(500); assert s.p.locator('#items .it').count() == 300
@test('0.1.27', 'rien n’est effacé sans confirmation, et Annuler prend la place du premier appui')
def _(s):
    with jetes(s, *TAS):
        s.p.click('#bin'); s.w(600); b = s.p.locator('#empty').bounding_box(); s.p.click('#empty'); s.w(300); assert s.t('#sureq') == 'Effacer 3 fichiers pour toujours ?'; n = s.p.locator('#nope').bounding_box(); y = b['y'] + b['height'] / 2; assert n['y'] <= y <= n['y'] + n['height']
        s.p.mouse.click(200, y); s.w(300); assert s.p.locator('#sure').is_hidden(); s.p.click('#empty'); s.w(200); s.js('app.back()'); s.w(300); assert s.p.locator('#trash').is_visible() and s.p.locator('#sure').is_hidden() and s.acts() == []
@test('0.1.27', 'un appui passe la découpe et mène à l’accueil, tout est bien effacé')
def _(s):
    with jetes(s, *TAS): broyer(s); s.w(700); assert s.p.locator('#cut .bot.fast').is_visible(); s.p.mouse.click(200, 400); s.w(500); assert s.p.locator('#map').is_visible() and len([a for a in s.acts() if a[0] == 'delete']) == 3 and '10,4 Go gagnés' in s.t('#tt')
@test('0.1.27', 'un fichier que le téléphone refuse d’effacer n’est pas compté')
def _(s):
    with jetes(s, *TAS): s.js("{const a=Etbim.act;const o=window.Etbim;app.res0=app.res;app.res=(n,e,r)=>{const l=LOG.at(-1);app.res0(n,l[0]=='delete'&&l[1]=='901'?'refus':e,r)}}"); broyer(s); s.w(700); s.p.mouse.click(200, 400); s.w(500); assert '+2,4 Go' in s.t('#gt') and '1 fichier n’a pas pu' in s.t('#tt') and '8 Go à libérer' in s.t('#bin'), s.t('#tt')
@test('0.1.27', 'à la mise à jour, la corbeille redevient une promesse et Gigo garde ses pièces')
def _(s):
    with jetes(s, FILM): jour(s, 8, dec={'901': 'toss'}, when={'901': [time.strftime('%Y-%m-%d'), 8 * G]}); assert '+0 Go' in s.t('#gt') and '8 Go à libérer' in s.t('#bin') and s.t('#wc') == '83', (s.t('#gt'), s.t('#wc'))
@test('0.1.27', 'ce qu’Android vide lui-même au bout de 30 jours compte comme gagné')
def _(s): jour(s, 0, real=1, dec={'990': 'toss'}, when={'990': ['2026-11-28', 3 * G]}); assert '+3 Go' in s.t('#gt'), s.t('#gt')
def lot(s): # douze photos arrivées aujourd'hui
    return recus(s, *[neuf(800 + i, f'J{i}.jpg', .06 - i / 1000, 'photo') for i in range(12)])
def ajouts(s): s.p.click('#won'); s.w(500); s.p.click('#sortd'); s.w(1300)
def long(s, q): b = s.p.locator(q).bounding_box(); x, y = b['x'] + 40, b['y'] + 40; s.fing('touchStart', [(x, y)]); s.w(600); s.fing('touchEnd', []); s.w(300)
def tape(s, q): b = s.p.locator(q).bounding_box(); s.fing('touchStart', [(b['x'] + 30, b['y'] + 40)]); s.fing('touchEnd', []); s.w(250)
coches = lambda s: s.js("[...document.querySelectorAll('#tiles .on')].map(b=>b.dataset.key).sort()")
@test('0.1.28', 'dans les ajouts du jour, un appui long coche, puis un appui coche ou décoche sans ouvrir')
def _(s):
    with lot(s):
        ajouts(s); assert s.p.locator('#mbar').is_hidden(); long(s, '[data-key="800"]'); assert coches(s) == ['800'] and s.p.locator('#mbar').is_visible() and s.p.locator('#walk').is_hidden(); tape(s, '[data-key="801"]'); tape(s, '[data-key="802"]'); tape(s, '[data-key="801"]'); assert coches(s) == ['800', '802'] and s.t('#title') == '2 choisis' and s.t('#mt') == 'Jeter 2' and s.p.locator('#map').is_visible(), coches(s)
        x = [s.p.locator(q).bounding_box()['x'] for q in ('#mt', '#mx', '#mk')]; assert x == sorted(x); s.js('app.back()'); s.w(300); assert coches(s) == [] and s.t('#title') == 'Ajouts du jour' and s.p.locator('#mbar').is_hidden()
@test('0.1.28', 'la grille ne bouge pas quand les cases apparaissent')
def _(s):
    with lot(s): ajouts(s); pos = "JSON.stringify([...document.querySelectorAll('#tiles button')].map(b=>{const r=b.getBoundingClientRect();return [b.dataset.key,Math.round(r.x),Math.round(r.y),Math.round(r.width)]}))"; a = s.js(pos); long(s, '[data-key="803"]'); s.w(300); assert s.js(pos) == a; s.js('app.back()'); s.w(300); assert s.js(pos) == a
@test('0.1.28', 'jeter le lot envoie tout à la corbeille d’un coup, et Annuler ramène tout')
def _(s):
    with lot(s):
        ajouts(s); s.p.click('#pickm'); s.w(200); s.p.click('#pickm'); s.w(200); assert s.t('#title') == '12 choisis' and s.t('#pickm') == 'Tout décocher'; tape(s, '[data-key="800"]'); assert s.t('#mt') == 'Jeter 11'; s.p.click('#mt'); s.w(1000)
        assert len([a for a in s.acts() if a[0] == 'trash']) == 11 and '11 fichiers à broyer' in s.t('#tt') and '1 fichier,' in s.t('#sub'), s.t('#sub'); s.js("document.getElementById('tu').click()"); s.w(1200); assert '12 fichiers' in s.t('#sub') and s.t('#bin') == 'Corbeille vide'
@test('0.1.28', 'garder le lot les marque gardés sans rien jeter, « Tout cocher » les évite ensuite')
def _(s):
    with lot(s): ajouts(s); long(s, '[data-key="800"]'); tape(s, '[data-key="801"]'); s.p.click('#mk'); s.w(400); assert s.p.locator('#tiles .kept').count() == 2 and s.acts() == [] and '2 fichiers gardés' in s.t('#tt'); s.p.click('#pickm'); s.p.click('#pickm'); s.w(200); assert s.t('#title') == '10 choisis'
@test('0.1.28', 'un appui long pendant la sélection montre la photo entière et garde les coches')
def _(s):
    with lot(s): ajouts(s); long(s, '[data-key="800"]'); long(s, '[data-key="801"]'); assert s.p.locator('#peek').is_visible() and 'J1.jpg' in s.t('#peek') and any(u == '/photo/801' for u in s.urls); s.p.click('#peek'); s.w(200); assert s.p.locator('#peek').is_hidden() and coches(s) == ['800']
@test('0.1.28', 'défiler ou appuyer court ne lance pas la sélection, l’accueil non plus')
def _(s):
    s.p.click('[aria-label^="Photos"]'); s.w(1200); s.one(200, 600, 200, 250); assert s.p.locator('#mbar').is_hidden(); s.js('app.back()'); s.w(900); long(s, '[aria-label^="Vidéos"]'); assert s.p.locator('#mbar').is_hidden()
@test('0.1.28', 'un fichier refusé reste coché')
def _(s):
    with lot(s): ajouts(s); s.js("app.res0=app.res;app.res=(n,e,r)=>{const l=LOG.filter(x=>x[0]=='trash').at(-1);app.res0(n,l&&l[1]=='801'?'refus':e,r)}"); long(s, '[data-key="800"]'); tape(s, '[data-key="801"]'); s.p.click('#mt'); s.w(700); assert coches(s) == ['801'] and '1 refusé' in s.t('#tt')
ms = lambda y, m, d: int(time.mktime((y, m, d, 12, 0, 0, 0, 0, -1)) * 1000)
def vieux(s): # de vieilles photos, sur trois mois et deux ans, copiées toutes le même jour ; une sans date
    l = [(700, 2023, 7, 3, .02), (701, 2023, 7, 20, .09), (702, 2023, 7, 21, .01), (703, 2023, 12, 25, .3), (704, 2024, 7, 1, .05)]
    return recus(s, *[{**f(i, f'V{i}.zip', g, 'doc', 'Tri/'), 'taken': ms(y, m, d)} for i, y, m, d, g in l], {**f(705, 'V705.zip', .2, 'doc', 'Tri/'), 'date': 0})
def tri(s, o=None):
    s.p.click('#bf'); s.w(400); s.p.click('[aria-label^="Tri"]'); s.w(900)
    if o: s.p.click(f'[data-o={o}]'); s.w(900)
def relance(s): s.p.reload(); s.p.wait_for_function("document.querySelectorAll('#tiles button').length>2"); s.w(300)
mois = lambda s: s.js("[...document.querySelectorAll('.mon h2')].map(x=>x.firstChild.textContent)")
cles = lambda s: s.js("[...document.querySelectorAll('#tiles button')].map(x=>x.dataset.key)")
@test('0.1.29', 'du plus ancien au plus récent, un intertitre à chaque mois, dans l’ordre de lecture')
def _(s):
    with vieux(s):
        tri(s); assert mois(s) == [] and cles(s)[0] == '703'; s.p.click('[data-o=old]'); s.w(500); assert mois(s) == ['Juillet 2023', 'Décembre 2023', 'Juillet 2024', 'Sans date'], mois(s)
        assert cles(s) == ['700', '701', '702', '703', '704', '705'] and s.t('.mon p') == '3 fichiers, 120 Mo', s.t('.mon p'); q = s.js("[...document.querySelectorAll('#tiles button')].map(b=>{const r=b.getBoundingClientRect();return [Math.round(r.y),Math.round(r.x)]})"); assert q == sorted(q), q
@test('0.1.29', 'du plus récent au plus ancien, sans date toujours à la fin, et l’appli retient ce choix')
def _(s):
    with vieux(s):
        tri(s, 'new'); assert mois(s) == ['Juillet 2024', 'Décembre 2023', 'Juillet 2023', 'Sans date'] and cles(s) == ['704', '703', '702', '701', '700', '705'], cles(s); relance(s); tri(s); assert mois(s)[0] == 'Juillet 2024' and s.p.get_attribute('[data-o=new]', 'aria-pressed') == 'true'
@test('0.1.29', 'un par un, on suit l’ordre choisi, en gardant comme en jetant')
def _(s):
    with vieux(s):
        tri(s, 'old'); assert s.t('#sort') == 'Trier du plus ancien au plus récent'; s.p.click('#sort'); s.w(800); assert s.t('#name') == 'V700.zip' and s.t('#pos') == 'Le plus ancien encore à trier' and '3 juil. 2023' in s.t('#meta'), s.t('#meta')
        s.p.click('#keep'); s.w(900); assert s.t('#name') == 'V701.zip'; s.p.click('#toss'); s.w(900); assert s.t('#name') == 'V702.zip'
@test('0.1.29', 'en sélection, l’intertitre coche tout le mois et rien d’autre')
def _(s):
    with vieux(s):
        tri(s, 'old'); s.p.click('.mon p'); assert coches(s) == []; s.p.click('#pickm'); s.p.click('.mon p'); s.w(200); assert coches(s) == ['700', '701', '702'] and s.t('#mt') == 'Jeter 3'; tape(s, '[data-key="701"]'); assert s.p.get_attribute('.mon b', 'aria-checked') == 'mixed'
        s.p.click('[data-o=new]'); s.w(500); assert coches(s) == ['700', '702']; s.p.click('[data-o=old]'); s.w(500); s.p.click('.mon p'); s.w(200); s.p.click('#mt'); s.w(900); assert mois(s)[0] == 'Décembre 2023' and len(s.acts()) == 3
@test('0.1.29', 'un mois de 300 photos : un seul intertitre, il reste en haut et le mois entier se coche')
def _(s):
    with recus(s, *[{**f(2000 + i, f'M{i}.jpg', .004, 'photo', 'Tri/'), 'taken': ms(2023, 8, 1 + i % 28)} for i in range(300)]):
        tri(s, 'old'); s.js("document.getElementById('tiles').scrollTop=2500"); s.w(500); assert mois(s) == ['Août 2023'] and s.js("Math.abs(document.querySelector('.mon').getBoundingClientRect().y-document.getElementById('tiles').getBoundingClientRect().y)") < 20; s.p.click('#pickm'); s.w(200); s.p.click('.mon p'); s.w(300); assert s.t('#mt') == 'Jeter 300'
        assert s.js("Math.min(...[...document.querySelectorAll('#tiles button')].map(b=>Math.min(b.offsetWidth,b.offsetHeight)))") >= 60
@test('0.1.29', 'toucher le nom du mois mène à un autre mois, même loin dans la liste')
def _(s):
    with recus(s, *[{**f(3000 + i, f'S{i}.jpg', .004, 'photo', 'Tri/'), 'taken': ms(2023 + i // 480, 1 + i // 40 % 12, 1 + i % 28)} for i in range(800)]):
        tri(s, 'old'); assert s.p.locator('.mon select').first.locator('option').count() == 20 and len(mois(s)) < 5; s.p.locator('.mon select').first.select_option('2024-03'); s.w(700); y = s.js("(q=>q.getBoundingClientRect().y-document.getElementById('tiles').getBoundingClientRect().y)(document.querySelector('.mon[data-m=\"2024-03\"]'))"); assert abs(y) < 20, y
        x = s.js("(r=>document.elementFromPoint(120,r.y+80).closest('button').dataset.key)(document.getElementById('tiles').getBoundingClientRect())"); assert 3560 <= int(x) < 3563, x
def annees(s): return recus(s, *[{**f(4000 + i, f'A{i}.jpg', .004, 'photo', 'Tri/'), 'taken': ms(2023 + i // 600, 1 + i // 50 % 12, 1 + i % 28)} for i in range(2400)])
@test('0.1.29', 'la poignée apparaît quand on défile ; on la saisit, les mois s’affichent et la liste file')
def _(s):
    with annees(s):
        tri(s, 'old'); assert not s.js("document.getElementById('fast').classList.contains('see')"); s.one(200, 600, 200, 300); s.w(200); assert s.js("document.getElementById('fast').classList.contains('see')")
        b = s.p.locator('#grip').bounding_box(); q = s.p.locator('#tiles').bounding_box(); x, y = b['x'] + 30, b['y'] + 28; s.fing('touchStart', [(x, y)]); s.w(100); assert s.p.locator('#bub').is_visible() and s.p.locator('#marks i').count() > 6; Y = q['y'] + 28 + (q['height'] - 56) / 2
        for k in range(1, 9): s.fing('touchMove', [(x, y + (Y - y) * k / 8)]); s.w(30)
        s.w(900); assert s.t('#bub') in ('Décembre 2024', 'Janvier 2025'), s.t('#bub'); z = s.js("(r=>document.elementFromPoint(100,r.y+90).closest('button').dataset.key)(document.getElementById('tiles').getBoundingClientRect())"); assert 5150 < int(z) < 5250, z
        s.fing('touchMove', [(x, q['y'] + q['height'] + 40)]); s.w(900); assert s.t('#bub') == 'Décembre 2026' and s.p.locator('[data-key="6399"]').is_visible(); s.fing('touchEnd', []); s.w(300); assert s.p.locator('#bub').is_hidden() and s.acts() == [] and s.p.locator('#map').is_visible(); s.w(1600); assert not s.js("document.getElementById('fast').classList.contains('see')")
@test('0.1.29', 'par poids, la poignée annonce la taille ; une liste courte n’en a pas')
def _(s):
    with annees(s): tri(s, 'size'); s.one(200, 600, 200, 300); b = s.p.locator('#grip').bounding_box(); s.fing('touchStart', [(b['x'] + 30, b['y'] + 28)]); s.w(100); assert s.t('#bub') == '4 Mo' and s.p.locator('#marks i').count() == 0; s.fing('touchEnd', [])
    with lot(s): s.p.click('[aria-label^="Vidéos"]'); s.w(900); s.js("document.getElementById('tiles').scrollTop=50"); s.w(200); assert not s.js("document.getElementById('fast').classList.contains('see')")
@test('0.1.29', 'les ajouts du jour et les valises gardent leur ordre, sans choix affiché')
def _(s):
    s.js("localStorage.setItem('etbim-ordre','old')")
    with lot(s): ajouts(s); assert s.p.locator('#ord').is_hidden() and mois(s) == [] and cles(s)[0] == '800' and 'plus gros' in s.t('#sort')
@test('0.1.29', 'sans date de prise de vue, celle du nom sert ; un numéro quelconque n’est pas une date')
def _(s):
    n = ['IMG-20230703-WA0001.jpg', 'PXL_20230815_143000123.jpg', 'Screenshot_2023-09-02-10-11-12.png', 'photo 20231325.jpg', 'IMG_4412020230704.jpg', 'VID_20231001_080000.mp4']
    with recus(s, *[f(6500 + i, x, .01, 'video' if x.endswith('4') else 'photo', 'Tri/') for i, x in enumerate(n)], {**f(6510, 'IMG_20230101_090000.jpg', .01, 'photo', 'Tri/'), 'taken': ms(2022, 5, 5)}):
        tri(s, 'old'); assert mois(s)[:5] == ['Mai 2022', 'Juillet 2023', 'Août 2023', 'Septembre 2023', 'Octobre 2023'] and len(mois(s)) == 6 and '2 fichiers' in s.p.locator('.mon p').last.inner_text(), mois(s)
@test('0.1.29', 'le téléphone donne la date de prise de vue')
def _(s): x = (R / 'app/src/main/java/fr/lebailly/etbim1go/Store.java').read_text(); assert 'DATE_TAKEN' in x and '"taken"' in x
def garde(s): s.p.click('#keep'); s.w(900)
@test('0.1.30', 'après « Je garde », Annuler ramène au fichier, de nouveau à trier')
def _(s):
    with vieux(s):
        tri(s, 'old'); s.p.click('#sort'); s.w(800); garde(s); assert s.t('#tt') == 'Gardé : V700.zip' and s.t('#name') == 'V701.zip'; s.p.click('#tu'); s.w(500); assert s.t('#name') == 'V700.zip' and s.t('#pos') == 'Le plus ancien encore à trier' and s.p.locator('#toast').is_hidden() and s.acts() == []
        s.js('app.back()'); s.w(900); assert s.p.locator('#tiles .kept').count() == 0
@test('0.1.30', 'trois fichiers gardés vite : Annuler remonte un par un')
def _(s):
    with vieux(s):
        tri(s, 'old'); s.p.click('#sort'); s.w(800); garde(s); garde(s); garde(s); vu = []
        for _ in range(3): s.p.click('#tu'); s.w(500); vu.append(s.t('#name'))
        assert vu == ['V702.zip', 'V701.zip', 'V700.zip'] and s.p.locator('#toast').is_hidden(), vu
@test('0.1.30', 'le message « Gardé » ne couvre pas la flèche retour, et s’efface en revenant à la liste')
def _(s):
    with recus(s, {**f(900, 'IMG-20230703-WA0001-un-nom-vraiment-tres-long.jpg', .06, 'photo', 'Tri/')}, f(901, 'b.jpg', .05, 'photo', 'Tri/')):
        tri(s, 'size'); s.p.click('#sort'); s.w(800); garde(s); t, k = s.p.locator('#toast').bounding_box(), s.js("(()=>{const e=document.elementFromPoint(40,66).closest('button');return e&&e.id})()"); assert k and k != 'tu' and t['height'] <= 66, (k, t); s.p.mouse.click(40, 66); s.w(900); assert s.p.locator('#map').is_visible() and s.p.locator('#toast').is_hidden()
@test('0.1.30', 'le dernier fichier gardé s’annule aussi, depuis la liste')
def _(s):
    with vieux(s):
        tri(s, 'old'); s.p.click('#sort'); s.w(800)
        for _ in range(6): garde(s)
        assert s.p.locator('#map').is_visible() and 'Bravo' in s.t('#tt'); s.p.click('#tu'); s.w(600); assert s.t('#name') == 'V705.zip' and s.t('#keep') == 'Je garde'
@test('0.1.30', 'un fichier gardé rouvert propose « Remettre à trier » ; glisser à droite le garde toujours')
def _(s):
    with vieux(s):
        tri(s, 'old'); s.p.click('#sort'); s.w(800); garde(s); s.js('app.back()'); s.w(900); s.p.click('[data-key="700"]'); s.w(800); assert s.t('#keep') == 'Remettre à trier'; s.one(120, 350, 360, 350); s.w(900); s.js('app.back()'); s.w(900); assert s.p.locator('#tiles .kept').count() == 1
        s.p.click('[data-key="700"]'); s.w(800); s.p.click('#keep'); s.w(500); assert s.t('#keep') == 'Je garde' and s.t('#name') == 'V700.zip' and 'Remis' in s.t('#tt'); s.js('app.back()'); s.w(900); assert s.p.locator('#tiles .kept').count() == 0
@test('0.1.30', '« Tout garder » d’une valise s’annule : la valise revient, à trier')
def _(s):
    with recus(s, neuf(501, 'a.mp4', .6), neuf(502, 'b.mp4', .6)):
        s.p.click('#walk'); s.w(1400); s.p.locator('.bag').first.click(); s.w(1400)
        if s.p.locator('#view').is_visible(): s.js('app.back()'); s.w(900)
        s.p.click('#all'); s.w(900); assert 'Valise triée' in s.t('#tt'), s.t('#tt'); s.p.click('#tu'); s.w(900); assert s.p.locator('#map').is_visible() and s.p.locator('#tiles button').count() == 2 and s.p.locator('#tiles .kept').count() == 0 and s.acts() == []
@test('0.1.30', 'en sélection, des fichiers tous gardés se remettent à trier, et cela s’annule')
def _(s):
    with lot(s):
        ajouts(s); long(s, '[data-key="800"]'); tape(s, '[data-key="801"]'); s.p.click('#mk'); s.w(400); long(s, '[data-key="800"]'); assert s.t('#mk') == 'Remettre 1 à trier'; tape(s, '[data-key="802"]'); assert s.t('#mk') == 'Garder 2'; tape(s, '[data-key="802"]'); tape(s, '[data-key="801"]'); s.p.click('#mk'); s.w(400)
        assert s.p.locator('#tiles .kept').count() == 0 and 'à trier de nouveau' in s.t('#tt'); s.p.click('#tu'); s.w(400); assert s.p.locator('#tiles .kept').count() == 2 and s.acts() == []
def deux(s): # deux gardés sur six
    tri(s, 'old'); long(s, '[data-key="700"]'); s.p.click('[data-key="703"]'); s.w(200); assert s.t('#mk') == 'Garder 2'; s.p.click('#mk'); s.w(500)
filtre = lambda s: s.js("[...document.querySelectorAll('#flt button')].map(b=>b.textContent+(b.getAttribute('aria-pressed')=='true'?'*':''))")
@test('0.1.31', 'un fichier gardé porte une pastille verte et garde son nom ; sans gardé, pas de filtre')
def _(s):
    with vieux(s):
        tri(s, 'old'); assert s.p.locator('#flt').is_hidden() and s.p.locator('.got').count() == 0; s.js('app.back()'); s.w(900); s.p.click('#bt'); deux(s); assert s.p.locator('#flt').is_visible() and s.p.locator('.kept .got').count() == 2 == s.p.locator('.got').count()
        q = s.p.locator('[data-key="700"]'); assert 'V700' in q.inner_text() and 'Gardé' not in q.inner_text() and ', gardé' in q.get_attribute('aria-label')
@test('0.1.31', 'le filtre montre tous les fichiers, seulement ceux à trier, ou seulement les gardés, et les totaux suivent')
def _(s):
    with vieux(s):
        deux(s); assert filtre(s) == ['Tous6*', 'À trier4', 'Gardés2'], filtre(s); s.p.click('[data-f=todo]'); s.w(500); assert cles(s) == ['701', '702', '704', '705'] and s.t('#sub').startswith('4 fichiers') and mois(s) == ['Juillet 2023', 'Juillet 2024', 'Sans date'] and s.t('.mon p').startswith('2 fichiers')
        s.p.click('[data-f=kept]'); s.w(500); assert cles(s) == ['700', '703'] and s.p.locator('#sort').is_hidden() and s.acts() == []; s.p.click('[data-f=all]'); s.w(500); assert len(cles(s)) == 6
@test('0.1.31', '« Tout cocher » ne prend jamais un gardé masqué ; dans « Gardés », il prend les gardés')
def _(s):
    with vieux(s):
        deux(s); s.p.click('[data-f=todo]'); s.w(400); s.p.click('#pickm'); s.p.click('#pickm'); s.w(200); assert s.t('#mt') == 'Jeter 4'; s.p.click('[data-f=kept]'); s.w(400); assert s.t('#mt') == 'Jeter'; s.p.click('#pickm'); s.w(200); assert s.t('#mk') == 'Remettre 2 à trier'; s.p.click('#mk'); s.w(500); assert s.p.locator('#flt').is_hidden() and len(cles(s)) == 6
@test('0.1.31', 'quand tout est gardé, « À trier » le dit et le filtre reste là')
def _(s):
    with vieux(s): tri(s, 'old'); s.p.click('#pickm'); s.p.click('#pickm'); s.p.click('#mk'); s.w(500); s.p.click('[data-f=todo]'); s.w(400); assert 'Tout est trié ici' in s.t('#tiles') and s.p.locator('#flt').is_visible(); s.p.click('[data-f=kept]'); s.w(400); assert len(cles(s)) == 6
@test('0.1.31', '« Gardés » ne suit pas dans une autre liste, ni au lancement suivant')
def _(s):
    with vieux(s):
        deux(s); s.p.click('[data-f=kept]'); s.w(400); s.js('app.back()'); s.w(900); s.p.click('[aria-label^="Tri"]'); s.w(900); assert filtre(s)[0] == 'Tous6*', filtre(s); s.p.click('[data-f=todo]'); relance(s); tri(s); assert filtre(s)[0] == 'Tous6*'
def applis(s, *l): s.applis = [dict(pkg=p, name=n, code=int(c * G), data=int(d * G), cache=int(k * G), sys=y) for p, n, c, d, k, y in l]; s.js('app.resume()'); s.w(900)
TROIS = (('a.jeu', 'Vieux jeu', 2, 1.2, .1, False), ('a.msg', 'Messagerie', .2, 3.5, .4, False), ('a.tel', 'Téléphone', .1, .05, 0, True))
nav = lambda s: s.js("[...document.querySelectorAll('section:not([hidden])')].map(x=>x.id)")
def mesapplis(s): s.p.click('#menu'); s.w(200); s.p.click('#ma'); s.w(900)
@test('0.1.32', 'plus de carré Applis sur l’accueil, ni par type ni par dossier ; une ligne dit où elles sont')
def _(s):
    applis(s, *TROIS); q = lambda: [x.get_attribute('aria-label') for x in s.p.locator('#tiles button').all()]; assert not any('Appli' in x for x in q()), q(); s.p.click('#bf'); s.w(400); assert not any('Appli' in x for x in q()); assert '7,6 Go d’applis' in s.t('#sub'), s.t('#sub'); s.p.click('#toapps'); s.w(900); assert s.t('#title') == 'Mes applis' and cles(s) == ['a.msg', 'a.jeu', 'a.tel'], cles(s)
@test('0.1.32', 'le menu mène à « Mes applis », et le retour ramène à l’accueil')
def _(s): applis(s, *TROIS); mesapplis(s); assert s.t('#title') == 'Mes applis' and '3 applis' in s.t('#sub'); s.js('app.back()'); s.w(900); assert s.p.locator('#seg').is_visible()
@test('0.1.32', 'sans l’autorisation, « Mes applis » l’explique ; une fois donnée, la liste s’ouvre')
def _(s):
    s.js("Etbim.state=()=>JSON.stringify({version:'0',pin:true,files:true,apps:false});app.resume()"); s.w(700); assert 'voir mes applis' in s.t('#sub'); mesapplis(s); assert nav(s) == ['perm']; s.js("Etbim.state=()=>JSON.stringify({version:'0',pin:true,files:true,apps:true});app.resume()"); s.w(1200); assert s.t('#title') == 'Mes applis' and cles(s) == ['a.b']
@test('0.1.32', 'la fiche prévient de ce qu’on perd, et « Désinstaller » passe par Android')
def _(s):
    applis(s, *TROIS); mesapplis(s); s.p.click('[data-key="a.jeu"]'); s.w(800); assert '1,2 Go' in s.t('#awarn') and 'perdu' in s.t('#awarn') and s.t('#aset') == 'Vider le cache, 100 Mo'; s.p.click('#adel'); s.w(100); assert s.js("LOG.filter(x=>x[0]=='uninstall').map(x=>x[1])") == ['a.jeu'] and s.acts() == []
    s.applis = [x for x in s.applis if x['pkg'] != 'a.jeu']; s.js('app.resume()'); s.w(1500); assert s.js("LOG.length") and s.js("JSON.stringify(localStorage)").count('3300000000') >= 1
@test('0.1.32', 'désinstallation annulée : rien n’est compté')
def _(s):
    applis(s, *TROIS); mesapplis(s); s.p.click('[data-key="a.jeu"]'); s.w(800); s.p.click('#adel'); s.js('app.resume()'); s.w(8500); assert nav(s) == ['app'] and s.p.locator('#toast').is_hidden() and '3300000000' not in s.js("JSON.stringify(localStorage)")
@test('0.1.32', 'une appli du téléphone n’a pas de bouton « Désinstaller »')
def _(s): applis(s, *TROIS); mesapplis(s); s.p.click('[data-key="a.tel"]'); s.w(800); assert s.p.locator('#adel').is_hidden() and 'fait partie du téléphone' in s.t('#awarn') and s.t('#aset') == 'Réglages de l’appli'
def fantome(s, i): s.js("app.res0=app.res;app.res=(n,e,r)=>{const l=LOG.filter(x=>x[0]=='trash').at(-1);app.res0(n,l&&l[1]=='%s'?'Ce fichier n’existe plus.':e,r)}" % i)
@test('0.1.33', 'jeter un fichier déjà disparu : il quitte la liste, on passe au suivant, sans gain')
def _(s):
    with vieux(s):
        tri(s, 'old'); s.p.click('#sort'); s.w(800); fantome(s, 700); s.p.click('#toss'); s.w(1000); assert 'déjà plus sur ton téléphone' in s.t('#tt') and s.t('#name') == 'V701.zip' and s.p.locator('#tu').is_hidden(), s.t('#tt'); s.js('app.back()'); s.w(900); assert '700' not in cles(s) and s.t('#bin') == 'Corbeille vide'
@test('0.1.33', 'dans un lot, un fichier déjà disparu n’empêche rien et ne compte pas')
def _(s):
    with lot(s): ajouts(s); fantome(s, 801); long(s, '[data-key="800"]'); tape(s, '[data-key="801"]'); tape(s, '[data-key="802"]'); s.p.click('#mt'); s.w(900); assert '2 fichiers à broyer' in s.t('#tt') and coches(s) == [] and not {'800', '801', '802'} & set(cles(s)), s.t('#tt')
@test('0.1.34', 'une photo d’un dossier masqué est demandée avec les fichiers si elle n’est pas avec les images')
def _(s): x = (R / 'app/src/main/java/fr/lebailly/etbim1go/Store.java').read_text(); i = x.index('static Uri uri('); y = x[i:x.index('\n    }\n', i)]; assert 'r.query(u,' in y and y.rstrip().endswith('return MediaStore.Files.getContentUri(v, id);')
@test('0.1.34', 'un long message technique reste dans son cadre')
def _(s): s.js("app.say('Android a refusé (IllegalStateException : java.io.FileNotFoundException: '+'x/'.repeat(60).replaceAll('/','y')+')')"); s.w(200); assert s.js("(t=>t.scrollWidth<=t.clientWidth+1)(document.getElementById('toast'))")
def version1(): return re.search(r'^## (\S+)', (R / 'CHANGELOG.md').read_text(), re.M)[1]
@test('0.1.35', 'toucher le logo ouvre la version et le journal, la plus récente en haut, sans ligne technique')
def _(s):
    s.p.locator('#splash').wait_for(state='hidden', timeout=9000)
    s.p.mouse.click(70, 22); s.w(500); assert s.p.locator('#news').is_visible() and s.t('#nver') == 'Version 0'; h = s.js("[...document.querySelectorAll('#nlist h3')].map(x=>x.firstChild.textContent)"); assert len(h) == 5 and h[0] == version1(), h; x = s.t('#nlist'); assert 'Nouveau' in x and not re.search(r'\bInterne\b', x) and '`' not in x
    s.p.click('#nall'); s.w(200); n = (R / 'CHANGELOG.md').read_text().count('\n## '); assert s.p.locator('#nlist h3').count() == n and s.p.locator('#nall').count() == 0 and not re.search(r'\bInterne\b', s.t('#nlist')) and 'undefined' not in s.t('#nlist')
@test('0.1.35', 'la fenêtre se ferme par la croix, le voile ou le retour, et laisse l’écran en place')
def _(s):
    s.p.click('[aria-label^="Photos"]'); s.w(900); t = s.t('#title')
    for f in (lambda: s.p.click('#nx'), lambda: s.p.mouse.click(200, 30), lambda: s.js('app.back()')): s.p.mouse.click(70, 22); s.w(400); assert s.p.locator('#news').is_visible(); f(); s.w(300); assert s.p.locator('#news').is_hidden() and s.t('#title') == t and s.p.locator('#map').is_visible()
@test('0.1.35', 'pendant le tri, la vidéo attend derrière la fenêtre et le même fichier revient')
def _(s):
    s.p.click('[aria-label^="Vidéos"]'); s.w(900); s.p.click('#sort'); s.w(900); n = s.t('#name'); s.p.mouse.click(70, 22); s.w(400); assert s.js("LOG.filter(x=>x[0]=='cover').map(x=>x[1])") == [True]; s.p.click('#nx'); s.w(300); assert s.js("LOG.filter(x=>x[0]=='cover').map(x=>x[1])") == [True, False] and s.t('#name') == n and s.p.locator('#view').is_visible() and s.acts() == []
@test('0.1.35', 'le logo ne mord pas sur la flèche retour, et le menu propose aussi « Version et nouveautés »')
def _(s):
    s.p.click('#menu'); s.w(200); s.p.click('#mn'); s.w(400); assert s.p.locator('#news').is_visible() and s.p.locator('#pop').is_hidden(); s.p.click('#nx')
    for st in ('jeu', 'creme', 'origine'): s.js(f"document.documentElement.dataset.style='{st}'"); s.p.click('[aria-label^="Photos"]'); s.w(900); l, b = s.p.locator('#brand').bounding_box(), s.p.locator('#back').bounding_box(); assert l['y'] + l['height'] <= b['y'] + .5 and l['height'] >= 40 and l['width'] < 220, (l, b); s.js('app.back()'); s.w(900)
@test('0.1.35', 'l’appli embarque le journal')
def _(s): assert "from '../CHANGELOG.md'" in (R / 'app/build.gradle').read_text() and 'asset("CHANGELOG.md"' in (R / 'app/src/main/java/fr/lebailly/etbim1go/MainActivity.java').read_text()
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

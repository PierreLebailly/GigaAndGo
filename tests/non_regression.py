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
        if u == '/index.html': return r.fulfill(path=A / 'index.html', content_type='text/html')
        if u.startswith('/fonts'): return r.fulfill(path=str(A) + u)
        if u == '/api/scan': return r.fulfill(json=dict(files=FILES, trash=TRASH, total=128 * G, free=11 * G))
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

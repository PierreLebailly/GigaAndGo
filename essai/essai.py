"""Joue l'appli sur un téléphone virtuel et vérifie sur le disque ce qui s'est vraiment passé."""
import html, os, re, shutil, struct, subprocess, time
os.makedirs('out', exist_ok=True); LOG = open('out/journal.txt', 'w')
def say(*a): print(*a, flush=True); print(*a, file=LOG, flush=True)
def sh(*c, t=120): return subprocess.run(c, capture_output=True, text=True, timeout=t).stdout
def adb(*c): return sh('adb', 'shell', *c)
k = 0
def shot(n):
    global k; k += 1
    open(f'out/{k:02d}-{n}.png', 'wb').write(subprocess.run(['adb', 'exec-out', 'screencap', '-p'], capture_output=True).stdout)
def nodes():
    adb('uiautomator dump /sdcard/u.xml'); x = adb('cat /sdcard/u.xml'); r = []
    for m in re.finditer(r'<node [^>]*>', x):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', m[0])); b = list(map(int, re.findall(r'\d+', a.get('bounds', ''))))
        t = html.unescape(a.get('text') or a.get('content-desc') or '')
        if t and len(b) == 4 and b[2] > b[0] and b[3] > b[1]: r.append((t, b))
    return r
def tap(p, wait=2.0):
    for _ in range(5):
        n = nodes(); f = [x for x in n if re.search(p, x[0])]
        if f:
            b = f[0][1]; adb(f'input tap {(b[0]+b[2])//2} {(b[1]+b[3])//2}'); time.sleep(wait); return True
        time.sleep(1.5)
    say('INTROUVABLE', p, [x[0] for x in n][:40]); shot('introuvable'); raise SystemExit('étape manquante : ' + p)
def ls(d='/sdcard/DCIM/Camera'): return adb(f'ls -A {d}').split('\n')[:-1]
def dater(src, dst, quand): # ajoute la date de prise de vue à un JPEG
    b = open(src, 'rb').read(); d = quand.encode() + b'\0'
    # Android ignore cette date si le fuseau manque et que la copie est plus récente
    t = b'II*\0' + struct.pack('<IH', 8, 1) + struct.pack('<HHII', 0x8769, 4, 1, 26) + struct.pack('<I', 0) + struct.pack('<H', 2) + struct.pack('<HHII', 0x9003, 2, 20, 56) + struct.pack('<HHII', 0x9011, 2, 7, 76) + struct.pack('<I', 0) + d + b'+01:00\0'
    x = b'Exif\0\0' + t; open(dst, 'wb').write(b[:2] + b'\xff\xe1' + struct.pack('>H', len(x) + 2) + x + b[2:])
def main():
    for _ in range(40):
        adb('mkdir -p /sdcard/DCIM/Camera /sdcard/Pictures /sdcard/Download')
        if 'Camera' in adb('ls /sdcard/DCIM'): break
        time.sleep(3)
    F = ['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi']; P = 'fr.lebailly.etbim1go'
    for i in range(6): sh(*F, '-i', f'mandelbrot=s=1600x1200:start_scale={3-i*.2}', '-frames:v', '1', f'p{i}.jpg'); sh('adb', 'push', f'p{i}.jpg', '/sdcard/Pictures/')
    # Soixante petites photos prises de juillet 2023 à juin 2024, toutes copiées aujourd'hui
    sh(*F, '-i', 'mandelbrot=s=320x240', '-frames:v', '1', 'petit.jpg'); os.makedirs('Vieux', exist_ok=True)
    for i in range(60): m = 6 + i // 5; y, n, j = 2023 + m // 12, m % 12 + 1, i % 5 + 10; dater('petit.jpg', f'Vieux/v{i:02d}.jpg', f'{y}:{n:02d}:{j} 12:00:00') if i % 2 else shutil.copy('petit.jpg', f'Vieux/IMG-{y}{n:02d}{j}-WA{i:04d}.jpg')
    sh('adb', 'push', 'Vieux', '/sdcard/Pictures/')
    # Deux grosses photos dont le fichier va disparaître dans le dos d'Android
    for n in ('fantome', 'parti'): sh(*F, '-i', 'mandelbrot=s=2600x1950', '-frames:v', '1', '-q:v', '1', f'{n}.jpg')
    sh('adb', 'push', 'fantome.jpg', '/sdcard/Pictures/')
    # Comme WhatsApp : une photo et une vidéo dans un dossier masqué de la galerie
    sh(*F, '-i', 'mandelbrot=s=2300x1700', '-frames:v', '1', '-q:v', '1', 'masquee.jpg'); sh(*F, '-i', 'testsrc=s=640x480:d=6', '-pix_fmt', 'yuv420p', 'cachee.mp4')
    PV = '/sdcard/Pictures/Prive'; adb(f'mkdir -p {PV}; touch {PV}/.nomedia'); sh('adb', 'push', 'masquee.jpg', PV + '/'); sh('adb', 'push', 'cachee.mp4', PV + '/')
    fiche = lambda n: adb(f'content query --uri content://media/external/images/media --projection _id --where "_display_name=\'{n}.jpg\'"').strip(); efface = lambda n: adb(f'su 0 rm /data/media/0/Pictures/{n}.jpg; su 0 ls /data/media/0/Pictures | grep -c {n}').strip(); dit = lambda: [x for x in text() if 'refusé' in x or 'plus' in x and 'téléphone' in x or '.jpg' in x]
    for n in ('guide', 'secret', 'casse'): sh('adb', 'push', f'essai/{n}.pdf', '/sdcard/Download/')
    adb('content call --uri content://media --method scan_volume --arg external_primary'); adb('settings put global hide_error_dialogs 1'); time.sleep(40)
    ids = lambda: re.findall(r'(firstInstallTime=.*|versionName=.*|apkSigningVersion=\d|signatures=.*)', adb(f'dumpsys package {P}'))
    def text(): return [x[0] for x in nodes()]
    def run(): adb(f'am start -W -n {P}/.MainActivity'); time.sleep(8)
    # 1. L'ancienne version, une pièce gagnée, puis la mise à jour signée avec la nouvelle clé
    say('ancienne', sh('adb', 'install', 'ancienne.apk'), ids()); adb(f'appops set --uid {P} MANAGE_EXTERNAL_STORAGE allow')
    if any('responding' in x[0] for x in nodes()): tap('^Wait$', 20)
    say('fantôme effacé', efface('fantome'), 'fiche', fiche('fantome')); run(); tap('^Photos', 3); tap('^Trier', 3); shot('fantome-ancien'); say('fantôme, ancienne version', dit()); tap('^Je garde', 3)
    shot('masquee-ancien'); tap('^Je jette', 2); shot('masquee-refus'); say('masquée, ancienne version', dit(), ls(PV)); tap('^Je garde', 3)
    tap('^Je jette', 4); adb('input keyevent BACK'); time.sleep(2); say('avant', [x for x in text() if 'parcours' in x or 'Corbeille' in x])
    adb(f'am force-stop {P}'); r = subprocess.run(['adb', 'install', '-r', 'nouvelle.apk'], capture_output=True, text=True); say('mise à jour', r.stdout, r.stderr, ids())
    r = subprocess.run(['adb', 'install', '-r', '-d', 'ancienne.apk'], capture_output=True, text=True); say('retour à la vieille clé, doit être refusé', (r.stdout + r.stderr)[-200:])
    import faux_drive; faux_drive.start(); adb('logcat -c'); run(); shot('telephone'); say('après', [x for x in text() if 'parcours' in x or 'Corbeille' in x or 'Terrain' in x])
    # PDF du téléphone
    pages = lambda: [x for x in text() if re.search(r'^\d+ / \d+$|^Page \d|PDF|Agrandir|entière', x)]
    tap('^Documents', 3); tap('^Trier', 4)
    for q in range(3):
        nom = next((x for x in text() if '.pdf' in x), '?'); say('PDF', nom, pages()); shot('tel-' + nom.split('.')[0])
        if nom.startswith('guide'):
            adb('input swipe 500 1300 500 500 300'); time.sleep(3); shot('defile'); say('défilé', pages()); tap('^Agrandir', 3); shot('grand'); say('agrandi', pages()); tap('^Page entière', 3)
            adb('input swipe 500 500 500 1300 150'); time.sleep(2); adb('input swipe 500 500 500 1300 150'); time.sleep(3); say('remonté, toujours ouvert ou fermé en haut', pages(), text()[:4])
            if not any(x == 'Je garde' for x in text()): tap('^Trier', 4)
        if q == 0: adb('input swipe 200 900 950 930 150'); time.sleep(3)
        else: tap('^Je garde', 3)
    say('après les PDF', text()[:8])
    if any(x.startswith('Retour') for x in text()): adb('input keyevent BACK'); time.sleep(2)
    # Zoom : deux appuis agrandissent là où l'on touche, puis l'image d'origine arrive en plus fin
    tap('^Photos', 3); tap('^Trier', 4); shot('photo'); adb('logcat -c')
    adb('input tap 700 1000 & sleep 0.12; input tap 700 1000; wait'); time.sleep(5); shot('zoom'); adb('input swipe 800 1000 300 1000 300'); time.sleep(2); shot('zoom-deplace'); say('zoom', [x for x in text() if 'garde' in x or '.jpg' in x])
    adb('input keyevent BACK'); time.sleep(2)
    if any(x.startswith('Retour') for x in text()): adb('input keyevent BACK'); time.sleep(2)
    # Valises : deux gros fichiers reçus, puis l'alerte du soir, appli fermée
    adb('truncate -s 1100M /sdcard/Download/film.mp4; truncate -s 1300M /sdcard/Movies/spectacle.mp4'); adb('content call --uri content://media --method scan_volume --arg external_primary'); time.sleep(15); run(); shot('accueil-valises'); say('valises', [x for x in text() if 'valise' in x])
    tap('valise', 4); shot('valises'); say('parcours valises', [x for x in text() if 'alise' in x])
    tap('^Menu', 2); tap('^Alerte du soir', 4); shot('permission'); say('permission', text()[:8])
    if any(re.search('^(Allow|Autoriser)$', x) for x in text()): tap('^(Allow|Autoriser)$', 3)
    shot('menu-soir'); say('réglage', text()[:14]); say('réveil', adb(f'dumpsys alarm | grep -A3 "etbim1go.SOIR" | head -6'))
    adb('input keyevent HOME'); time.sleep(1); adb(f'am kill {P}'); adb('truncate -s 1200M /sdcard/Movies/troisieme.mp4'); adb('content call --uri content://media --method scan_volume --arg external_primary'); time.sleep(12)
    sh('adb', 'root'); time.sleep(5); say('envoi', adb(f'am broadcast -a {P}.SOIR -n {P}/.Evening')); time.sleep(6); adb('cmd statusbar expand-notifications'); time.sleep(3); shot('alerte'); say('alerte', [x for x in text() if 'Gigo' in x or 'fichier' in x])
    adb(f'am broadcast -a {P}.SOIR -n {P}/.Evening'); time.sleep(3); say('une seule', adb(f'dumpsys notification --noredact | grep -c "NotificationRecord.*{P}"'))
    tap('Gigo a reçu', 9); shot('alerte-ouverte'); say('alerte ouverte', [x for x in text() if 'alise' in x])
    adb('rm /sdcard/Download/film.mp4 /sdcard/Movies/spectacle.mp4 /sdcard/Movies/troisieme.mp4'); adb('content call --uri content://media --method scan_volume --arg external_primary'); time.sleep(8); adb(f'am force-stop {P}'); run()
    # Fantômes : absent des listes, et un fichier qui disparaît pendant le tri
    if any(x == 'Retour' for x in text()): adb('input keyevent BACK'); time.sleep(2)
    say('masquée, type', adb("content query --uri content://media/external/file --projection _display_name:media_type:mime_type --where \"_data like '%Prive%'\""))
    tap('^Photos', 4); shot('masquee-liste'); tap('^masquee.jpg', 4); shot('masquee'); say('masquée', [x for x in text() if 'aperçu' in x or 'masquee' in x])
    tap('^Je jette', .5); tap('^Annuler$', 3); shot('masquee-annulee'); say('masquée annulée', ls(PV), [x for x in text() if 'refus' in x or 'masquee' in x]); tap('^Je jette', 7); say('masquée jetée', ls(PV))
    adb('input keyevent BACK'); time.sleep(3); adb('input keyevent BACK'); time.sleep(2); tap('Broyer', 4); say('broyeur, écran', text()[:25]); shot('broyeur-masquee'); adb('input keyevent BACK'); time.sleep(3)
    for _ in range(2):
        if any(x.startswith('Retour') for x in text()): adb('input keyevent BACK'); time.sleep(3)
    tap('^Vidéos', 4); shot('cachee-liste'); tap('^cachee.mp4', 4); shot('cachee'); tap('version et nouveautés', 3); shot('journal'); say('journal', text()[:14]); adb('input keyevent BACK'); time.sleep(2); shot('journal-ferme'); say('vidéo masquée', [x for x in text() if re.search(r'^0:|aperçu|cachee|lit pas', x)]); tap('^Je jette', 3); say('vidéo jetée', ls(PV)); adb('input keyevent BACK'); time.sleep(3)
    if any(x == 'Retour' for x in text()): adb('input keyevent BACK'); time.sleep(2)
    tap('^Photos', 4); say('fantôme dans la liste, doit être absent', [x for x in text() if 'fantome' in x or 'fichiers' in x], 'fiche', fiche('fantome')); adb('input keyevent BACK'); time.sleep(2); sh('adb', 'push', 'parti.jpg', '/sdcard/Pictures/'); adb('content call --uri content://media --method scan_volume --arg external_primary'); time.sleep(5); adb(f'am force-stop {P}'); run()
    tap('^Photos', 4); shot('sans-fantome'); say('sans fantôme', [x for x in text() if '.jpg' in x or 'fichiers' in x][:5]); tap('^Trier', 4); say('parti effacé', efface('parti')); tap('^Je jette', 2); shot('parti'); say('parti', dit()); adb('input keyevent BACK'); time.sleep(3); say('fiche parti', fiche('parti'), [x for x in text() if 'fichiers' in x])
    adb('input keyevent BACK'); time.sleep(2)
    # Garder puis annuler, puis remettre à trier un fichier déjà gardé
    if any(x == 'Retour' for x in text()): adb('input keyevent BACK'); time.sleep(2)
    nom = lambda: [x for x in text() if re.search(r'\.jpg|à trier|gardé|Je garde', x)][:5]
    tap('^Photos', 4); tap('^Trier', 4); say('garde 0', nom()); tap('^Je garde', 1); shot('garde'); tap('^Annuler$', 3); say('garde annulé', nom()); shot('garde-annule')
    adb('input keyevent BACK'); time.sleep(3)
    # Un gardé se voit, et le filtre
    if any(x == 'Retour' for x in text()): adb('input keyevent BACK'); time.sleep(2)
    fl = lambda: [x for x in text() if re.search(r'^(Tous|À trier|Gardés)|fichiers?, |, gardé', x)][:7]
    tap('^Photos', 4); tap('^Trier', 4); tap('^Je garde', 3); adb('input keyevent BACK'); time.sleep(3); shot('garde-liste'); say('filtre tous', fl())
    tap('^Gardés', 3); shot('garde-seul'); say('filtre gardés', fl()); tap('^À trier', 3); say('filtre à trier', fl())
    tap('^Gardés', 3); tap('gardé$', 4); tap('^Remettre à trier', 3); adb('input keyevent BACK'); time.sleep(3); say('filtre fini', fl()); adb('input keyevent BACK'); time.sleep(2)
    # Par date : les mois en intertitres, puis la poignée de défilement
    if any(x == 'Retour' for x in text()): adb('input keyevent BACK'); time.sleep(2)
    tap('^Photos', 4); tap('^Plus anciens', 3); shot('anciens'); mo = lambda: [x for x in text() if re.search(r'^\D+ 20\d\d$', x) or 'fichiers,' in x][:8]; say('anciens', mo())
    w, h = map(int, re.findall(r'(\d+)x(\d+)', adb('wm size'))[-1]); adb(f'input swipe {w//2} {h*6//10} {w//2} {h*5//10} 300'); time.sleep(.6); shot('poignee')
    adb(f'input swipe {w//2} {h*6//10} {w//2} {h*5//10} 200; input swipe {w-50} {h*33//100} {w-50} {h*60//100} 2500 & sleep 2.2; screencap -p /sdcard/tenue.png; wait'); time.sleep(1); sh('adb', 'pull', '/sdcard/tenue.png', 'out/19-tenue.png'); shot('poignee-apres'); say('après la poignée', mo())
    tap('^Plus récents', 3); shot('recents'); say('récents', mo()); tap('^Plus gros', 3); adb('input keyevent BACK'); time.sleep(2)
    # Sélection : appui long, deux appuis courts, l'aperçu, puis le lot à la corbeille
    if any(x == 'Retour' for x in text()): adb('input keyevent BACK'); time.sleep(2)
    tap('^Photos', 4); c = [x for x in nodes() if re.match(r'p\d\.jpg', x[0])]; mid = lambda b: f'{(b[0]+b[2])//2} {(b[1]+b[3])//2}'; say('photos', [x[0] for x in c])
    adb(f'input swipe {mid(c[0][1])} {mid(c[0][1])} 900'); time.sleep(1.5); adb(f'input tap {mid(c[1][1])}'); time.sleep(1); shot('coches'); say('cochés', [x for x in text() if 'chois' in x or 'Jeter' in x or 'Garder' in x or 'Tout' in x])
    adb(f'input swipe {mid(c[2][1])} {mid(c[2][1])} 900'); time.sleep(2); shot('apercu'); say('aperçu', [x for x in text() if 'aperçu' in x or '.jpg' in x][:4]); adb('input keyevent BACK'); time.sleep(1.5)
    n0 = len(ls('/sdcard/Pictures')); tap('^Jeter 2', 3); shot('lot'); n1 = [x for x in ls('/sdcard/Pictures') if 'trashed' in x]; say('lot jeté', n0, n1, [x for x in text() if 'broyer' in x]); time.sleep(8)
    adb('input keyevent BACK'); time.sleep(2)
    # Mes applis : sans accès, avec accès, puis désinstaller pour de vrai, annuler d'abord
    say('sans carré', text()[:12]); tap('voir mes applis', 3); shot('applis-acces'); say('accès', text()[:4]); adb('input keyevent BACK'); time.sleep(2)
    sh('adb', 'install', 'jetable.apk'); adb(f'appops set {P} GET_USAGE_STATS allow'); adb(f'am force-stop {P}'); run(); time.sleep(4); la = lambda: 'jetable' in adb('pm list packages fr.essai')
    tap('^Menu', 2); tap('^Mes applis', 5); shot('applis'); say('applis', text()[:9]); tap('^Jetable', 4); shot('fiche'); say('fiche', [x for x in text() if 'cache' in x or 'sinstall' in x or 'données' in x])
    tap('^Désinstaller$', 4); shot('confirme'); say('confirme', text()[:6]); tap('^(Cancel|Annuler)$', 5); say('annulé', la(), text()[:6])
    tap('^Désinstaller$', 4); tap('^OK$', 9); shot('desinstallee'); say('désinstallée', not la(), [x for x in text() if 'sinstall' in x or 'applis' in x or 'gagné' in x.lower()])
    adb('input keyevent BACK'); time.sleep(2); adb('input keyevent BACK') if any(x == 'Retour' for x in text()) else None; time.sleep(2)
    # 2. Le vrai écran de Google, sans compte sur ce téléphone
    tap('^Terrain', 2); shot('liste'); tap('^Google Drive', 4); shot('connexion'); tap('^Connecter', 10); shot('google'); say('Google', adb('dumpsys activity activities | grep -m1 topResumedActivity'), text()[:14])
    adb('input keyevent BACK'); time.sleep(3)
    if 'etbim1go/.Main' not in adb('dumpsys activity activities | grep -m1 topResumedActivity'): adb('input keyevent BACK'); time.sleep(3)
    shot('refus'); say('refus', text())
    # 3. Le même jeu sur le faux Drive
    adb('mkdir -p /sdcard/Download; touch /sdcard/Download/drive-essai'); adb(f'am force-stop {P}'); run()
    for _ in range(10): # l'écran de départ peut encore couvrir la page
        if any('Terrain de jeu' in x for x in text()): break
        time.sleep(1.5)
    if any('jeu : Téléphone' in x for x in text()): tap('^Terrain', 2); tap('^Google Drive', 6)
    shot('drive'); say('drive', text())
    tap('^Par dossier', 2); shot('dossiers'); say(text()[:16]); tap('^Par type', 2)
    tap('^Vidéos', 4); shot('videos'); tap('^Trier', 5); shot('video'); tap('^Lire$', 5); shot('video-lue'); say('vidéo', text(), adb('dumpsys audio | grep state:started | tail -1')[-120:])
    tap('^Conférence', 2); adb('input text Nouveau'); time.sleep(1); tap('^Renommer$', 3); say('renommé', faux_drive.D['conference']['name'])
    tap('^Je jette', 1); shot('fete'); say('parcours', [x for x in text() if 'aujourd' in x or 'Continuer' in x or 'Annuler' in x]); shot('fete2'); time.sleep(6); say('retour', text()[:12]); say('jeté', faux_drive.D['conference']['trashed'], text()[:8]); adb('input keyevent BACK'); time.sleep(2); shot('apres')
    if any(x.startswith('Retour') for x in text()): adb('input keyevent BACK'); time.sleep(2)
    tap('^Audio', 3); tap('^Trier', 4); tap('^Lire$', 4); shot('son'); say('son', text()); adb('input keyevent BACK'); time.sleep(1); adb('input keyevent BACK'); time.sleep(2)
    tap('^Documents', 3); tap('^Trier', 4); shot('zip'); tap('^Je garde', 4); time.sleep(3); shot('pdf'); say('pdf', text(), 'copies', adb('run-as '+P+' ls cache')); tap('^Ouvrir', 6); shot('ouvrir'); say('ouvrir', adb('dumpsys activity activities | grep -m1 topResumedActivity')); run(); adb('input keyevent BACK'); time.sleep(1); adb('input keyevent BACK'); time.sleep(2)
    tap('^Photos', 5); shot('photos'); adb('input swipe 500 1800 500 600 200'); time.sleep(4); shot('photos-bas'); adb('input keyevent BACK'); time.sleep(2)
    tap('à libérer', 3); shot('broyeur'); say('broyeur', text()); tap('Nouveau.*corbeille', 2); shot('choisi'); tap('^Récupérer', 1); shot('sauve'); time.sleep(3); say('récupérés', [k for k, v in faux_drive.D.items() if v['trashed']], text()[:8])
    tap('^Broyer', 2); shot('sur'); say('sûr', [x for x in text() if 'Effacer' in x or 'Broyer' in x or 'Annuler' in x]); tap('^Broyer', 0); time.sleep(.7); shot('decoupe'); time.sleep(1.5); shot('decoupe2'); time.sleep(6); shot('vide'); say('vidé', [k for k, v in faux_drive.D.items() if v['trashed']], 'vieux1234' in faux_drive.D, text())
    say('échanges', '\n'.join(faux_drive.LOG[:60]))
    adb('svc wifi disable; svc data disable'); time.sleep(3); adb(f'am force-stop {P}'); run(); shot('hors-ligne'); say('hors ligne', text()); adb('svc wifi enable; svc data enable')
    adb('input keyevent BACK'); time.sleep(4); shot('retour-tel'); say('retour au téléphone', text()[:12])
    adb('input keyevent HOME'); time.sleep(2)
    say('FIN'); say(adb('logcat -d -b main,system,crash,events | grep -iE "etbim|Gigango|lowmemorykiller|FATAL|SIGABRT|SIGSEGV|am_kill|am_proc_died|am_crash|render process" | grep -v "E chromium" | tail -60')[-9000:])
try: main()
except (Exception, SystemExit) as e: say('ARRÊT', repr(e)); say(adb('logcat -d -b main,system,crash,events | grep -iE "etbim|Gigango|lowmemorykiller|FATAL|SIGABRT|SIGSEGV|am_kill|am_proc_died|am_crash|render process" | grep -v "E chromium" | tail -60')[-9000:]); shot('arret')

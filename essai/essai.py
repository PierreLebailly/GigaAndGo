"""Joue l'appli sur un téléphone virtuel et vérifie sur le disque ce qui s'est vraiment passé."""
import html, os, re, subprocess, time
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
def main():
    adb('mkdir -p /sdcard/DCIM/Camera /sdcard/Pictures /sdcard/Download')
    F = ['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi']
    for n, src, mb in [('Grand gala.mp4', 'testsrc2', 1200), ('Balade.mp4', 'smptebars', 300), ('Chat.mp4', 'testsrc', 90)]:
        sh(*F, '-i', src + '=s=1280x720:d=20', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', n); os.truncate(n, mb * 10**6); sh('adb', 'push', n, '/sdcard/DCIM/Camera/', t=600)
    for i in range(12): sh(*F, '-i', f'mandelbrot=s=1600x1200:start_scale={3-i*.2}', '-frames:v', '1', f'p{i}.jpg'); sh('adb', 'push', f'p{i}.jpg', '/sdcard/Pictures/')
    open('a.zip', 'wb').truncate(60 * 10**6); sh('adb', 'push', 'a.zip', '/sdcard/Download/Archive.zip')
    adb('content call --uri content://media --method scan_volume --arg external_primary'); adb('settings put global hide_error_dialogs 1'); say('avant', ls())
    say(sh('adb', 'install', '-r', 'app/build/outputs/apk/debug/app-debug.apk'))
    P = 'fr.lebailly.etbim1go'; adb('logcat -c'); adb(f'am start -W -n {P}/.MainActivity'); time.sleep(6); shot('accueil')
    adb(f'appops set --uid {P} MANAGE_EXTERNAL_STORAGE allow'); adb('input keyevent HOME'); time.sleep(1)
    adb(f'am start -W -n {P}/.MainActivity'); time.sleep(6); shot('carte-sans-applis')
    adb(f'appops set {P} GET_USAGE_STATS allow'); adb('input keyevent HOME'); time.sleep(1); adb(f'am start -W -n {P}/.MainActivity'); time.sleep(7); shot('carte'); say([x[0] for x in nodes()])
    tap('Par dossier'); shot('dossiers'); tap('Par type')
    tap('^Vidéos'); time.sleep(3); shot('videos'); tap('^Trier'); time.sleep(2); shot('lecteur')
    tap('^Lire$', 4); shot('lecture'); say([x[0] for x in nodes()])
    tap('^Renommer$'); shot('renommer'); adb('input text Nouveau'); time.sleep(1); adb('input keyevent ENTER'); time.sleep(3); shot('renomme'); say('après renommage', ls())
    tap('Je jette', 1.5); shot('bim'); say('après jeter', ls())
    tap('Oups'); time.sleep(2); say('après récupérer', ls()); shot('recupere')
    s = [x for x in nodes() if 'Je garde' in x[0]]
    adb('input motionevent DOWN 800 900; for x in 750 700 650 600 550 500; do input motionevent MOVE $x 900; done'); shot('carte-gauche')
    adb('for x in 600 700 800 900 1000 1050; do input motionevent MOVE $x 900; done'); shot('carte-droite')
    adb('input motionevent MOVE 810 900; input motionevent UP 810 900'); time.sleep(1.5); shot('carte-revenue'); say('relâchée au milieu', ls())
    adb('input swipe 800 900 150 900 300'); time.sleep(2.5); shot('balaye'); say('après balayage', ls())
    tap('Au suivant'); tap('Je garde'); shot('apres-garde')
    adb('input keyevent BACK'); time.sleep(1); adb('input keyevent BACK'); time.sleep(1)
    tap('^Photos'); time.sleep(3); shot('photos'); adb('input keyevent BACK'); time.sleep(1)
    tap('^Applis'); time.sleep(3); shot('applis'); adb('input keyevent BACK'); time.sleep(1)
    tap('^Documents'); tap('^Trier'); tap('Je jette'); say('téléchargements', ls('/sdcard/Download'))
    time.sleep(1); tap(r'^Corbeille \('); time.sleep(2); shot('corbeille')
    say('place avant', adb('df /data | tail -1')); tap('^Vider'); shot('sur'); tap('^Sûr', 5); shot('vide')
    say('après vidage', ls(), ls('/sdcard/Download')); say('place après', adb('df /data | tail -1'))
    adb('cmd uimode night yes'); time.sleep(6); shot('sombre')
    adb('cmd uimode night no'); time.sleep(3); sh('adb', 'root'); time.sleep(4)
    p0 = adb('pidof ' + P); say('coupe le moteur', adb('pkill -f webview:sandboxed; echo $?')); time.sleep(6); shot('apres-coupure')
    say('même appli', p0 == adb('pidof ' + P), [x[0] for x in nodes()][:4])
    adb('input keyevent HOME'); time.sleep(2)
    b = next(b for t, b in nodes() if t.startswith('etBim')); x, y = (b[0]+b[2])//2, (b[1]+b[3])//2
    adb(f'input swipe {x} {y} {x} {y} 1200'); time.sleep(2); shot('appui-long'); tap('^Widgets?$', 3); shot('choix-widget')
    b = next(b for t, b in nodes() if re.search('carrés', t)); say('widget', b)
    adb(f'input draganddrop {(b[0]+b[2])//2} {b[1]-250} 540 700 3000'); time.sleep(12); shot('widget'); say([x[0] for x in nodes()])
    adb('input keyevent HOME'); time.sleep(2); shot('widget-accueil')
    if tap('^Vidéos, ', 5): shot('depuis-widget')
    say('FIN'); say(adb('logcat -d -b main,system,crash,events | grep -iE "etbim|lowmemorykiller|FATAL|SIGABRT|SIGSEGV|am_kill|am_proc_died|am_crash|render process" | grep -v "E chromium" | tail -60')[-9000:])
try: main()
except (Exception, SystemExit) as e: say('ARRÊT', repr(e)); say(adb('logcat -d -b main,system,crash,events | grep -iE "etbim|lowmemorykiller|FATAL|SIGABRT|SIGSEGV|am_kill|am_proc_died|am_crash|render process" | grep -v "E chromium" | tail -60')[-9000:]); shot('arret')

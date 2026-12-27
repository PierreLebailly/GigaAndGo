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
    for _ in range(40):
        adb('mkdir -p /sdcard/DCIM/Camera /sdcard/Pictures /sdcard/Download')
        if 'Camera' in adb('ls /sdcard/DCIM'): break
        time.sleep(3)
    F = ['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi']
    for n, src, mb in [('Grand gala.mp4', 'testsrc2', 1200), ('Balade.mp4', 'smptebars', 300), ('Chat.mp4', 'testsrc', 90)]:
        sh(*F, '-i', src + '=s=1280x720:d=20', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', n); os.truncate(n, mb * 10**6); sh('adb', 'push', n, '/sdcard/DCIM/Camera/', t=600)
    for i in range(12): sh(*F, '-i', f'mandelbrot=s=1600x1200:start_scale={3-i*.2}', '-frames:v', '1', f'p{i}.jpg'); sh('adb', 'push', f'p{i}.jpg', '/sdcard/Pictures/')
    open('a.zip', 'wb').truncate(60 * 10**6); sh('adb', 'push', 'a.zip', '/sdcard/Download/Archive.zip')
    adb('content call --uri content://media --method scan_volume --arg external_primary'); adb('settings put global hide_error_dialogs 1'); say('avant', ls())
    say(sh('adb', 'install', '-r', 'app/build/outputs/apk/debug/app-debug.apk'))
    time.sleep(45)
    if any('responding' in x[0] for x in nodes()): tap('^Wait$', 20)
    P = 'fr.lebailly.etbim1go'; adb('logcat -c'); adb(f'am start -W -n {P}/.MainActivity'); [(time.sleep(.3), shot('ouverture')) for _ in range(3)]; time.sleep(6); shot('accueil')
    adb(f'appops set --uid {P} MANAGE_EXTERNAL_STORAGE allow'); adb('input keyevent HOME'); time.sleep(1)
    adb(f'am start -W -n {P}/.MainActivity'); time.sleep(6); shot('carte-sans-applis')
    adb(f'appops set {P} GET_USAGE_STATS allow')
    # Appareil photo : une vraie photo prise par l'appli ; Messages : un dossier à son identifiant ; YouTube : un dossier à son nom
    for c in sh('adb', 'shell', 'pm list packages').split():
        if 'camera' in c: adb(f'pm grant {c[8:]} android.permission.CAMERA; pm grant {c[8:]} android.permission.ACCESS_FINE_LOCATION; pm grant {c[8:]} android.permission.RECORD_AUDIO')
    adb('am start -a android.media.action.STILL_IMAGE_CAMERA'); time.sleep(12)
    for q in ('^NEXT$', '^(OK|Got it|GOT IT|DENY|ALLOW|While using the app)$'):
        f = [x for x in nodes() if re.search(q, x[0])]
        if f: adb(f'input tap {(f[0][1][0]+f[0][1][2])//2} {(f[0][1][1]+f[0][1][3])//2}'); time.sleep(4)
    shot('photo'); adb('input keyevent 27'); time.sleep(4); adb('input keyevent 27'); time.sleep(6); shot('photo2'); adb('input keyevent HOME')
    adb('mkdir -p /sdcard/Android/media/com.google.android.apps.messaging/recus "/sdcard/Movies/YouTube exports"'); sh('adb', 'push', 'p1.jpg', '/sdcard/Android/media/com.google.android.apps.messaging/recus/'); sh('adb', 'push', 'Chat.mp4', '/sdcard/Movies/YouTube exports/export.mp4', t=300)
    adb('content call --uri content://media --method scan_volume --arg external_primary'); time.sleep(5)
    say('créateurs', adb("content query --uri content://media/external/file --projection _display_name:owner_package_name:relative_path --where \"_size>0\"")[:2500])
    adb(f'am force-stop {P}'); adb(f'am start -W -n {P}/.MainActivity'); time.sleep(10); tap('^Applis', 3); shot('applis'); say([x[0] for x in nodes()])
    for a in ('Camera', 'Messages', 'YouTube,'):
        for _ in range(4):
            if any(re.search('^' + a, x[0]) for x in nodes()): break
            adb('input swipe 540 1500 540 900 300'); time.sleep(2)
        if any(re.search('^' + a, x[0]) for x in nodes()):
            tap('^' + a, 3); shot('appli-' + a.strip(',')); say(a, [x[0] for x in nodes()])
            if any('Trier ses' in x[0] for x in nodes()): tap('^Trier ses', 3); shot('ses-fichiers'); say([x[0] for x in nodes()]); adb('input keyevent BACK'); time.sleep(2)
            adb('input keyevent BACK'); time.sleep(2)
        else: say('pas de carré visible', a)
    adb('input keyevent BACK'); time.sleep(2); tap('^Applis', 3); tap('^Chrome', 3); tap('^Ouvrir', 12); shot('chrome'); adb('pm clear com.android.chrome'); time.sleep(3); adb(f'am start -W -n {P}/.MainActivity'); time.sleep(5); shot('retour'); say('ménage', [x[0] for x in nodes()])
    say('FIN'); say(adb('logcat -d -b main,system,crash,events | grep -iE "etbim|lowmemorykiller|FATAL|SIGABRT|SIGSEGV|am_kill|am_proc_died|am_crash|render process" | grep -v "E chromium" | tail -60')[-9000:])
try: main()
except (Exception, SystemExit) as e: say('ARRÊT', repr(e)); say(adb('logcat -d -b main,system,crash,events | grep -iE "etbim|lowmemorykiller|FATAL|SIGABRT|SIGSEGV|am_kill|am_proc_died|am_crash|render process" | grep -v "E chromium" | tail -60')[-9000:]); shot('arret')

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
    time.sleep(20); say(sh('adb', 'install', '-r', 'app/build/outputs/apk/debug/app-debug.apk')); P = 'fr.lebailly.etbim1go'
    adb('logcat -G 16M'); adb('logcat -c')
    for n in range(5):
        if n: adb('am force-stop ' + P); adb('pm clear ' + P); time.sleep(4)
        say('--- lancement', n, adb(f'am start -W -n {P}/.MainActivity').split('\n')[1:4])
        for t in range(9):
            time.sleep(2); a = adb('dumpsys activity activities | grep -m1 topResumedActivity'); say(t * 2 + 2, 's', a.strip()[-90:], adb('pidof ' + P).strip())
        shot(f'lancement-{n}')
    open('out/complet.txt', 'w').write(adb('logcat -d -b main,system,crash,events -v time | grep -iE "am_|wm_|etbim|lowmemory|killinfo|sandboxed|input_interaction|onBack|force stop|AndroidRuntime"'))
try: main()
except Exception as e: say('ARRÊT', repr(e))

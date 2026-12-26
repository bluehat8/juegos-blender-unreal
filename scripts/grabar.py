"""Graba un video del juego de verdad, para juzgar movimiento (cámara, animaciones, sustos): en fotos no se ve.
  python grabar.py Calle guion.py salida.mp4        ejemplo de guion: ejemplos/guion_camara.py
El guion define historia(): un generador que mueve al jugador y hace un «yield» por cuadro. Recibe w (mundo), c (personaje) y pc (control),
y pide el comienzo y el final con filmar(True) y filmar(False). Va cuadro por cuadro a 30 por segundo: 20 segundos de video tardan unos 2 minutos.
"""
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from comun import SKILL, Juego, Termometro, Unreal, esperar_juego, exigir_cerrado

if len(sys.argv) != 4:
    sys.exit(__doc__)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
j, t0 = Juego(), time.time()
exigir_cerrado()
guion, sal = Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
d = Path(j.uproject).parent / 'Saved/Screenshots/WindowsEditor'
viejos = {f.name for f in d.glob('MovieFrame*')} if d.exists() else set()
tmp = Path(tempfile.mkdtemp(prefix='grabar_'))
fin = tmp / 'fin.txt'
p = subprocess.Popen([str(j.exe()), str(j.uproject), '%s/Mapas/%s' % (j.contenido, sys.argv[1]), '-game', '-RenderOffscreen', '-windowed', '-ResX=960', '-ResY=540',
                      '-nosound', '-UseFixedTimeStep', '-FPS=30', '-ExecCmds=t.MaxFPS 30,DisableAllScreenMessages'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
gpu = Termometro(j.gpu_max, p)
gpu.start()
u = Unreal(j)
try:
    u.conectar(300, p)
    esperar_juego(u, p)
    ok, t = u.archivo(SKILL / 'unreal' / 'grabar_juego.py', GUION=guion.as_posix(), FIN=fin.as_posix())
    if not ok:
        print(t)
    while ok and p.poll() is None and not fin.exists() and time.time() - t0 < 900:
        time.sleep(1)
    time.sleep(2)
finally:
    u.cerrar()
    if p.poll() is None:
        p.terminate()
        p.wait(30)
n = sorted(f for f in d.glob('MovieFrame*') if f.name not in viejos) if d.exists() else []
(tmp / 'cuadros').mkdir()
for f in n:
    shutil.move(str(f), tmp / 'cuadros' / f.name)
r = fin.read_text('utf-8') if fin.exists() else 'NO TERMINÓ'
print('%s, %d cuadros, %s, %.0f s' % (r, len(n), gpu.informe(), time.time() - t0))
if n:
    subprocess.run([j.blender, '-b', '--factory-startup', '-P', str(SKILL / 'blender' / 'video.py'), '--', str(tmp / 'cuadros'), str(sal), '30'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print('%s, %d KB. Cuadros sueltos en %s' % (sal, sal.stat().st_size // 1024 if sal.exists() else 0, tmp / 'cuadros'))
sys.exit(0 if r == 'listo' and sal.exists() else 1)

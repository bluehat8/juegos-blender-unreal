"""Capturas reales del juego (con Lumen), sin ventana. Es la única forma confiable de juzgar cómo se ve.
  python fotos.py Laguna carpeta                       todas las cámaras de la escena (las de Blender)
  python fotos.py Laguna carpeta muelle rancho         solo esas
  python fotos.py Laguna carpeta esquina:1,2,1.6,4,8,1 una vista suelta: x,y,z del ojo y del punto que mira (metros de Blender) y, si hace falta, el ángulo
  python fotos.py Laguna carpeta py=toca.py muelle     corre un Python entre foto y foto (w = el mundo en juego)
"""
import json
import math
import shutil
import sys
import time
from pathlib import Path
from comun import MUNDO, Juego, Termometro, Unreal, esperar_juego, exigir_cerrado, lanzar_juego

if len(sys.argv) < 3:
    sys.exit(__doc__)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
j = Juego()
mapa, salida, pedidos = sys.argv[1], Path(sys.argv[2]).resolve(), sys.argv[3:]
salida.mkdir(parents=True, exist_ok=True)
cam = {}
for f in sorted((j.dir_importar / 'Escenas').glob('*.json')):
    if mapa in (f.stem, 'Recorrido'):
        cam.update(json.loads(f.read_text('utf-8')).get('camaras', {}))
vistas = []
for a in pedidos or cam:
    if a.startswith('py='):
        vistas.append(('py', Path(a[3:]).read_text('utf-8'), 0))
    elif ':' in a:
        q = [float(v) for v in a.split(':')[1].split(',')]
        vistas.append((a.split(':')[0], q[:6], q[6] if len(q) > 6 else 75.))
    elif a in cam:
        vistas.append((a, cam[a]['pos'] + cam[a]['mira'], cam[a].get('fov', 75.)))
    else:
        sys.exit('No hay una cámara «%s». Las que hay: %s' % (a, ', '.join(cam) or 'ninguna'))
if not vistas:
    sys.exit('La escena no tiene cámaras: agregá una en Blender o pasá nombre:x,y,z,mx,my,mz')
exigir_cerrado()
capturas = j.uproject.parent / 'Saved' / 'Screenshots'
t0 = time.time()
p = lanzar_juego(j, '%s/Mapas/%s' % (j.contenido, mapa))
gpu = Termometro(j.gpu_max, p)
gpu.start()
u = Unreal(j)
falta = 0
try:
    u.conectar(300, p)
    esperar_juego(u, p)
    for i, (nombre, q, fov) in enumerate(vistas):
        if nombre == 'py':
            print(u.corre(MUNDO + q)[1].strip(), flush=True)
            continue
        x, y, z, a, b, c = q
        d = (a - x, -(b - y), c - z)
        yaw, pitch = math.degrees(math.atan2(d[1], d[0])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
        antes = set(capturas.rglob('*.png'))
        # Cámara propia del mapa: quieta y sin choques. Moviendo al jugador, la vista no queda donde se pidió.
        r = u.corre(MUNDO + '''c=unreal.GameplayStatics.get_all_actors_of_class(w,unreal.CameraActor)
if c:
    k=c[0].camera_component;k.set_editor_property('field_of_view',%f);k.set_editor_property('constrain_aspect_ratio',False)
    c[0].set_actor_location_and_rotation(unreal.Vector(%f,%f,%f),unreal.Rotator(0,%f,%f),False,True)
    g=unreal.GameplayStatics;g.get_player_controller(w,0).set_view_target_with_blend(c[0]);q=g.get_player_pawn(w,0)
    if q:q.set_actor_hidden_in_game(True)   # si no, el cuerpo tapa las vistas que pasan por el inicio
    print('CAMARA')
''' % (fov, x * 100, -y * 100, z * 100, pitch, yaw))[1]
        if 'CAMARA' not in r:
            print('el mapa no tiene cámara de capturas:', r[:300])
        time.sleep(9 if i else 14)       # la exposición y Lumen se acomodan a la vista nueva
        u.corre(MUNDO + "for k in ('r.HighResScreenshotDelay 90','HighResShot 1600x900'):unreal.SystemLibrary.execute_console_command(w,k)")
        t, nueva = time.time(), None
        while time.time() - t < 45 and p.poll() is None and not nueva:
            time.sleep(1)
            nueva = next((f for f in capturas.rglob('*.png') if f not in antes), None)
        if nueva:
            time.sleep(1.5)
            shutil.copy(nueva, salida / (nombre + '.png'))
        else:
            falta += 1
        print(nombre, 'captura' if nueva else 'SIN captura', '%.0f s' % (time.time() - t0), flush=True)
finally:
    u.cerrar()
    if p.poll() is None:
        p.terminate()
    print(gpu.informe())
sys.exit(1 if falta else 0)

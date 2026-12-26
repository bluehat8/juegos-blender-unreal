"""Prueba el juego de verdad, con teclas simuladas y el mismo código que usa la persona al jugar.
  python probar.py Laguna aguas          cada agua: cae, flota, llega al fondo, sube y sale
  python probar.py Laguna rutas          camina las rutas de juego.json: "rutas": {"entrada": [[x,y],[x,y,z],...]}
  python probar.py Calle eventos         cada zona de evento se dispara y cada cosa recorre su camino
  python probar.py Calle revela          lo que se detiene a mirar: sigue si no lo alumbran, y muestra la cara si lo alumbran
  python probar.py Calle camara          la cámara respira, pisa, se asoma sin atravesar paredes, da la vuelta y al 0 % queda quieta
  python probar.py Calle pasos           cada paso suena cuando la vista baja, y según lo que se pisa
  python probar.py Laguna aguas rutas linterna eventos
Los resultados van saliendo línea por línea; las que empiezan con FALLA son las que hay que mirar.
"""
import json
import sys
import time
from comun import SKILL, Juego, Termometro, Unreal, esperar_juego, exigir_cerrado, lanzar_juego

if len(sys.argv) < 3:
    sys.exit(__doc__)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
j = Juego()
exigir_cerrado()
log = j.registros / 'prueba.log'
log.unlink(missing_ok=True)
t0 = time.time()
p = lanzar_juego(j, '%s/Mapas/%s' % (j.contenido, sys.argv[1]), audio=bool({'eventos', 'revela', 'pasos'} & set(sys.argv[2:])))
gpu = Termometro(j.gpu_max, p)
gpu.start()
u = Unreal(j)
n = fallas = 0
fin = False
try:
    u.conectar(300, p)
    esperar_juego(u, p)
    ok, t = u.archivo(SKILL / 'unreal' / 'prueba_juego.py', REGISTRO=log.as_posix(), QUE=sys.argv[2:])
    if t.strip():
        print(t.strip())
    while ok and p.poll() is None and time.time() - t0 < 1200 and not fin:
        time.sleep(1)
        L = log.read_text('utf-8').splitlines() if log.exists() else []
        for l in L[n:]:
            d = json.loads(l)
            mal = d.get('bien') is False or 'error' in d
            fallas += mal
            fin = fin or 'fin' in d or 'error' in d
            print(('FALLA ' if mal else '      ') + ', '.join('%s: %s' % q for q in d.items()), flush=True)
        n = len(L)
finally:
    u.cerrar()
    if p.poll() is None:
        p.terminate()
    print('%s, %.0f s, %s' % (gpu.informe(), time.time() - t0, 'NO TERMINÓ' if not fin else 'todo bien' if not fallas else '%d fallas' % fallas))
sys.exit(0 if fin and not fallas else 1)

"""Corre Python dentro del editor de Unreal que ya está abierto.
  python ue.py archivo.py [CLAVE=valor ...]
  python ue.py -c "import unreal; print(unreal.SystemLibrary.get_engine_version())"
"""
import sys
from comun import Juego, Unreal

if len(sys.argv) < 2:
    sys.exit(__doc__)
u = Unreal(Juego()).conectar(20)
try:
    if sys.argv[1] == '-c':
        ok, t = u.corre(sys.argv[2])
    else:
        ok, t = u.archivo(sys.argv[1], **dict(a.split('=', 1) for a in sys.argv[2:]))
    print(t.rstrip())
finally:
    u.cerrar()
sys.exit(0 if ok else 1)

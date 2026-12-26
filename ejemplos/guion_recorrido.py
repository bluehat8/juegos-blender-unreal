"""Guion de ejemplo para scripts/grabar.py: camina una ruta de juego.json por el mundo unido, para ver el paso de una escena a otra.
  python grabar.py Recorrido SK/ejemplos/guion_recorrido.py recorrido.mp4
"""
import math
import unreal
import juego_base as B

G, V = unreal.GameplayStatics, unreal.Vector
# De la calle, por el portón, a la casona, y por la zanja a la laguna: x, y en metros de Blender
RUTA = [[-.75, -3.6], [-.75, -6.4], [-.3, -9.5], [.1, -13.5], [.2, -15.8], [.2, -17.6], [-1.1, -19.5], [-1.1, -22.6], [-1.1, -25.]]


def paso(meta=None):
    d = G.get_world_delta_seconds(w)
    B.PRUEBA.clear()
    B.PRUEBA['avance'] = 0.
    if meta:
        o, r = c.get_actor_location(), pc.get_control_rotation()
        x, y = meta[0] * 100 - o.x, -meta[1] * 100 - o.y
        n = math.hypot(x, y)
        falta = (math.degrees(math.atan2(y, x)) - r.yaw + 180.) % 360. - 180.
        pc.set_control_rotation(unreal.Rotator(0., r.pitch * .97, r.yaw + max(-55. * d, min(55. * d, falta * .08))))
        if abs(falta) < 50.:
            c.add_movement_input(V(x / n, y / n, 0.), 1.)
            B.PRUEBA['avance'] = 1.
        return n
    return 0.


def historia():
    c.set_actor_location(V(35., 50., 110.), False, True)
    pc.set_control_rotation(unreal.Rotator(0., 0., 95.))
    for _ in range(150):                                                # que terminen de cargar las escenas
        paso()
        yield
    filmar(True)
    for _ in range(30):
        paso()
        yield
    for q in RUTA:
        n = 0
        while paso(q) > 50. and n < 450:
            n += 1
            yield
    for _ in range(75):
        paso()
        yield
    filmar(False)

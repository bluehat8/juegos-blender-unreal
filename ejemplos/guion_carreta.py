"""Guion de ejemplo para scripts/grabar.py: la noche del pueblo con un candil en la mano. Ladran todos, se callan de golpe, y en ese silencio viene la carreta.
  python grabar.py Calle SK/ejemplos/guion_carreta.py carreta.mp4
"""
import math
import unreal
import juego_base as B
import juego_eventos as EV

G, V = unreal.GameplayStatics, unreal.Vector


def dt():
    return G.get_world_delta_seconds(w)


def girar(p, k):
    """Lleva la vista hacia p, un poco por cuadro."""
    r, d = pc.get_control_rotation(), unreal.MathLibrary.find_look_at_rotation(pc.player_camera_manager.get_camera_location(), p)
    g = lambda x: (x + 180.) % 360. - 180.
    pc.set_control_rotation(unreal.Rotator(0., r.pitch + g(d.pitch - r.pitch) * k, r.yaw + g(d.yaw - r.yaw) * k))


def anda(s, meta=None, mira=None, k=.05, hasta=lambda: False, **teclas):
    """Pasan s segundos (o hasta que se cumpla algo): camina hacia meta y mira hacia mira, los dos en metros de Blender o como función."""
    t = 0.
    while t < s and not hasta():
        t += dt()
        B.PRUEBA.clear()
        B.PRUEBA.update(dict(avance=0.), **teclas)
        q = mira() if callable(mira) else mira and V(mira[0] * 100, -mira[1] * 100, mira[2] * 100)
        if q:
            girar(q, k)
        if meta:
            o = c.get_actor_location()
            x, y = meta[0] * 100 - o.x, -meta[1] * 100 - o.y
            n = math.hypot(x, y)
            if n > 25.:
                c.add_movement_input(V(x / n, y / n, 0.), 1.)
                B.PRUEBA['avance'] = 1.
        yield


def historia():
    c.set_actor_location(V(-60., -2080., 110.), False, True)
    pc.set_control_rotation(unreal.Rotator(0., 0., -92.))
    yield from anda(2.5)
    filmar(True)
    yield from anda(1.5)
    yield from anda(4.6, (-1.3, 29.), (-2.2, 40., 1.5))                 # entra en la zona: ladran todos los perros
    yield from anda(1.6, None, (3.5, 36., 1.5), .03)
    k = EV.E['cam']['Carreta']
    yield from anda(6., (-2.2, 33.2), (-8., 41., 1.6), .04, lambda: k.estado == 'anda')
    k.s = max(k.s, 430.)                                                # para no esperarla
    yield from anda(9., (-2.6, 34.2), lambda: k.sitio(1.6)[0] + V(0, 0, 90), .04, lambda: k.fase == 'para')
    yield from anda(3.4, None, lambda: k.cara(), .05)                   # se calla y mira
    yield from anda(5., (-4.6, 37.6), lambda: k.cara(), .10, lambda: k.fase == 'cara')      # con un candil hay que arrimarse
    yield from anda(2.6, None, lambda: k.cara(), .16)
    yield from anda(5.4)                                                # lo negro, el fósforo, y ya no está
    filmar(False)

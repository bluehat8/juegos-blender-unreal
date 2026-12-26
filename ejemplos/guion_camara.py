"""Guion de ejemplo para scripts/grabar.py: recorre la calle de adobe usando cada movimiento de la cámara y termina en la revelación.
  python grabar.py Calle SK/ejemplos/guion_camara.py camara.mp4
"""
import math
import unreal
import juego_base as B
import juego_eventos as EV

G, V = unreal.GameplayStatics, unreal.Vector


def dt():
    return G.get_world_delta_seconds(w)


def anda(s, adelante=0., lado=0., dobla=0., **teclas):
    """Camina s segundos y dobla tantos grados, con esas teclas apretadas (Q, E, X, M, F, fuerte)."""
    t = 0.
    while t < s:
        t += dt()
        B.PRUEBA.clear()
        B.PRUEBA.update(dict(avance=0.), **teclas)
        r = pc.get_control_rotation()
        if dobla:
            k = math.sin(math.pi * min(1., t / s)) * math.pi / 2        # arranca y frena suave, como una mano
            pc.set_control_rotation(unreal.Rotator(0., r.pitch, r.yaw + dobla * k * dt() / s))
            r = pc.get_control_rotation()
        for e, x in ((r.get_forward_vector(), adelante), (r.get_right_vector(), lado)):
            if x:
                c.add_movement_input(V(e.x, e.y, 0.), x)
        yield


def apuntar(p, k=.14):
    """Lleva la vista hacia p, un poco por cuadro."""
    r, d = pc.get_control_rotation(), unreal.MathLibrary.find_look_at_rotation(pc.player_camera_manager.get_camera_location(), p)
    g = lambda x: (x + 180.) % 360. - 180.
    pc.set_control_rotation(unreal.Rotator(0., r.pitch + g(d.pitch - r.pitch) * k, r.yaw + g(d.yaw - r.yaw) * k))


def historia():
    c.set_actor_location(V(-60., -2750., 110.), False, True)
    pc.set_control_rotation(unreal.Rotator(0., 1., -88.))
    yield from anda(1.2)
    filmar(True)
    yield from anda(1.6)                                # respira
    yield from anda(2.4, 1.)                            # camina
    yield from anda(.9)
    yield from anda(1.1, E=1)                           # se asoma
    yield from anda(.8)
    yield from anda(1.8, 1., fuerte=1.)                 # corre y frena
    yield from anda(.8)
    for s in (1.1, .6):                                 # media vuelta, y otra
        yield from anda(.1, X=1)
        yield from anda(s)
    k = EV.E['cam']['Carreta']
    if k.estado != 'anda':
        k.arrancar()
    k.s = 720.                                          # se adelanta para no esperarla
    yield from anda(1.4, 1., dobla=-38.)
    t = 0.
    while k.fase != 'para' and t < 6.:
        t += dt()
        yield from anda(.03)
    yield from anda(3.6)                                # la mirada va sola hacia la figura
    yield from anda(.1, F=1)
    t = 0.
    while k.fase != 'cara' and t < 1.6:
        t += dt()
        apuntar(k.cara())
        yield from anda(.03)
    yield from anda(3.4)                                # la cara, el sobresalto y lo negro
    filmar(False)

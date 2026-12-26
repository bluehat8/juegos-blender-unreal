"""Guion de ejemplo para scripts/grabar.py: tierra, vereda de piedra, corrida y parada, para oír que cada paso coincide con la vista.
  python grabar.py Calle SK/ejemplos/guion_pasos.py pasos.mp4
"""
import unreal
import juego_base as B
import juego_pasos as P

G, V = unreal.GameplayStatics, unreal.Vector


def anda(s, adelante=0., rumbo=None, **teclas):
    """Camina s segundos; si se pide un rumbo, dobla hacia ahí de a poco."""
    t = 0.
    while t < s:
        d = G.get_world_delta_seconds(w)
        t += d
        B.PRUEBA.clear()
        B.PRUEBA.update(dict(avance=0.), **teclas)
        r = pc.get_control_rotation()
        if rumbo is not None:
            falta = (rumbo - r.yaw + 180.) % 360. - 180.
            pc.set_control_rotation(unreal.Rotator(0., r.pitch, r.yaw + max(-70. * d, min(70. * d, falta))))
        if adelante:
            e = pc.get_control_rotation().get_forward_vector()
            c.add_movement_input(V(e.x, e.y, 0.), adelante)
        yield


def historia():
    c.set_actor_location(V(-60., -1250., 110.), False, True)
    pc.set_control_rotation(unreal.Rotator(0., -8., -90.))
    yield from anda(1.5)
    filmar(True)
    yield from anda(.8)
    yield from anda(3.2, 1.)                        # tierra
    yield from anda(.9)
    t = 0.
    while P.piso(w, c) != 'Piedra' and t < 4.:      # dobla hasta subir a la vereda
        t += G.get_world_delta_seconds(w)
        yield from anda(.03, 1., -150.)
    yield from anda(3.4, 1., -90.)                  # piedra
    yield from anda(1.2, 1., -90., fuerte=1.)       # apura y para
    yield from anda(1.4)
    filmar(False)

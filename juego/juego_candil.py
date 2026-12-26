"""Candil de mano, en lugar de la linterna: "luz": "candil" en juego.json. Se enciende con un fósforo y se sopla con F (o Y en el mando).
Alumbra poco y para todos lados: se ve lo que está cerca, y lo que está lejos se adivina. La llama es la que manda: tiembla, se tumba si uno corre, y en el agua se apaga.
Las piezas las pone el importador (blender/candil.py): candil:cuerpo, candil:llama, candil:alma, candil:brasa, candil:luz (alumbra el mundo) y candil:propia (alumbra solo al candil).
Se usa igual que juego_linterna: E['fuerza'], cerrar(), morir(), asomar(), ALCANCE.
"""
import math
import unreal
import juego_base as B
import juego_nado as N

LUMENES, PROPIA, NITS = 90., .16, (90., 340.)   # la luz del mundo; la que recibe el propio candil; brillo de la llama y de su alma
ALCANCE = (680., .88)                            # desde cuántos cm, y mirando qué tan derecho, alumbra una cara
LUGAR = (43., 16.5, -23.5)                       # la base del candil, desde los ojos (cm)
LIMPIO = dict(w=None, P=None, luz=None, on=True, tecla=False, fuerza=0., muerta=0., reloj=0., n=0, prende=0., op=0., brasa=0., asoma=(0., 0.), meta=(1., 1.), foco=[1., 1.], cono=None, giro=None, res=[0.] * 4, viento=[0., 0.], antes=None)
E = dict(LIMPIO, res=[0.] * 4, viento=[0., 0.])
V, R, ML = unreal.Vector, unreal.Rotator, unreal.MathLibrary


def buscar(w, c):
    G, cam = unreal.GameplayStatics, c.get_component_by_class(unreal.CameraComponent)
    P = {k: (G.get_all_actors_with_tag(w, 'candil:' + k) or [None])[0] for k in ('cuerpo', 'llama', 'alma', 'brasa', 'luz', 'propia')}
    if not cam or not all(P.values()):
        return False
    K = unreal.AttachmentRule.KEEP_RELATIVE
    P['cuerpo'].attach_to_component(cam, '', K, K, K, False)
    P['cuerpo'].set_actor_relative_location(V(*LUGAR), False, True)
    P['pie'] = V(*[float(v) for v in B.etiquetas(P['cuerpo'])['pie'].split(':')])
    for k in ('llama', 'alma', 'brasa', 'luz', 'propia'):
        P[k].attach_to_actor(P['cuerpo'], '', K, K, K, False)
        P[k].set_actor_relative_location(P['pie'] + V(0, 0, dict(luz=2.2, propia=6.).get(k, 0.)), False, True)
        P[k].set_actor_relative_rotation(R(), False, True)
    for k in ('llama', 'alma', 'brasa'):
        m = P[k].static_mesh_component
        P['m_' + k] = m.create_dynamic_material_instance(0, m.get_material(0))
    s = (G.get_all_actors_with_tag(w, 'linterna') or [None])[0]
    if s:                                                   # el haz queda para un solo momento: cuando algo se deja ver
        s.attach_to_component(cam, '', K, K, K, False)
        s.set_actor_relative_location(V(24., 4., -6.), False, True)
        P['haz'] = s.get_component_by_class(unreal.SpotLightComponent)
        P['haz'].set_intensity(0.)
        P['haz'].set_temperature(2300.)
        s.set_actor_hidden_in_game(False)
    for a in G.get_all_actors_with_tag(w, 'aviso'):
        a.set_actor_hidden_in_game(True)
    P['L'], P['L2'] = (P[k].get_component_by_class(unreal.PointLightComponent) for k in ('luz', 'propia'))
    E.update(w=w, P=P, luz=P['L'], on=True, prende=.6, antes=None, giro=None, res=[0.] * 4, viento=[0., 0.])
    return True


def cerrar(ancho=1., brillo=1.):
    """Algo se deja ver: la llama se achica y toda la luz va a parar ahí."""
    E['meta'] = (ancho, brillo)


def morir(s):
    """Un soplo que no es de uno. Queda la brasa; a los s segundos se prende otro fósforo."""
    E['muerta'] = float(s)
    if E['w'] and E['on']:
        B.sonar(E['w'], 'A_Soplo', .9, .8)


def asomar(y, z):
    E['asoma'] = (y, z)


def cuadro(dt):
    w = B.mundo()
    if not w:
        if E['w'] is not None:
            E.update(LIMPIO, res=[0.] * 4, viento=[0., 0.])
        return
    c, pc = B.jugador(w)
    if not c or not pc:
        return
    if E['w'] is not w:
        E['n'] -= 1
        if E['n'] >= 0:
            return
        E['n'] = 30
        if not buscar(w, c):
            return
    dt = min(dt, .05)
    E['reloj'] += dt
    t, P, moja = E['reloj'], E['P'], N.E['modo'] == 'agua'
    k = bool(B.PRUEBA.get('F')) if B.PRUEBA else bool(B.tecla(pc, 'F', 'Gamepad_FaceButton_Top'))
    if k and not E['tecla'] and not E['muerta'] and not (moja and not E['on']):
        E['on'] = not E['on']
        B.sonar(w, 'A_Fosforo' if E['on'] else 'A_Soplo', .7)
        E['prende'] = .55 if E['on'] else 0.                # lo que tarda el fósforo
    E['tecla'] = k
    if moja and E['on']:
        E['on'] = False
        B.sonar(w, 'A_Siseo', .7)
    if E['muerta'] > 0.:
        E['muerta'] = max(0., E['muerta'] - dt)
        if not E['muerta'] and E['on']:
            E['prende'] = .55
            B.sonar(w, 'A_Fosforo', .7)
    E['prende'] = max(0., E['prende'] - dt)
    meta = 1. if E['on'] and not E['muerta'] and not E['prende'] else 0.
    f = E['fuerza'] + (meta - E['fuerza']) * (1. - math.exp(-(6. if meta else 22.) * dt))
    f = 0. if f < .004 else f
    E['brasa'] = 1. if f > .3 else max(0., E['brasa'] - dt / 3.2)

    # ---- la mano: llega tarde al girar y se hamaca con el paso
    r, v = pc.get_control_rotation(), c.get_velocity()
    g, rap = E['giro'] or (r.yaw, r.pitch), math.hypot(v.x, v.y)
    wy, wp = ((r.yaw - g[0] + 180.) % 360. - 180.) / dt, ((r.pitch - g[1] + 180.) % 360. - 180.) / dt
    E['giro'] = (r.yaw, r.pitch)
    q = E['res']                                            # rolido, su velocidad, cabeceo, su velocidad
    for i, m in ((0, max(-13., min(13., wy * .055))), (2, max(-8., min(8., wp * .05 + rap * .010)))):
        q[i + 1] += dt * (70. * (m - q[i]) - 4.4 * q[i + 1])
        q[i] += dt * q[i + 1]
    p = min(1., rap / 380.)
    a = E['asoma']
    P['cuerpo'].set_actor_relative_location(V(LUGAR[0], LUGAR[1] + a[0] - .22 * q[0] + .5 * math.sin(t * .9), LUGAR[2] + a[1] - .14 * q[2] + .35 * math.sin(t * 1.4 + 1.)), False, True)
    P['cuerpo'].set_actor_relative_rotation(R(roll=q[0] + 1.2 * math.sin(t * .8), pitch=-r.pitch * .35 + q[2], yaw=-18.), False, True)      # se lo lleva derecho aunque uno mire al piso

    # ---- la llama
    n = .5 * math.sin(t * 5.3 + 1.7 * math.sin(t * 2.1)) + .3 * math.sin(t * 11.7 + 2. * math.sin(t * 3.7)) + .2 * math.sin(t * 19.1)      # nunca igual, y nunca a los saltos
    e = E['viento']
    for i, m in enumerate((v.x, v.y)):                      # se tumba hacia atrás del que camina, y tarda en volver
        e[i] += (max(-1.1, min(1.1, -m / 330.)) - e[i]) * (1. - math.exp(-7. * dt))
    brillo = f * (1. + .13 * n) * (1. - .30 * p)
    F = [x + (y - x) * (1. - math.exp(-5. * dt)) for x, y in zip(E['foco'], E['meta'])]
    chica = 1. - .8 * max(0., 1. - F[0]) / .6               # mientras algo se deja ver, la llama casi se ahoga
    if f != E['fuerza'] or f > 0.:
        eje = V(e[0] + .10 * math.sin(t * 3.1), e[1] + .10 * math.sin(t * 2.7 + 2.), 1.)
        for k, i in (('llama', 0), ('alma', 1)):
            P[k].set_actor_hidden_in_game(f <= .02)
            P[k].set_actor_rotation(ML.make_rot_from_z(eje), True)
            P[k].set_actor_scale3d(V((.8 + .2 * f) * (1. + .10 * p), .8 + .2 * f, max(.05, f * chica * (1. + .20 * n - .32 * p))))
            P['m_' + k].set_scalar_parameter_value('Intensidad', NITS[i] * max(.1, brillo))
        for l, x in ((P['L'], LUMENES * chica), (P['L2'], PROPIA)):
            l.set_visibility(f > 0.)
            l.set_intensity(x * brillo)
        P['luz'].set_actor_relative_location(P['pie'] + V(1.2 * math.sin(t * 6.1), 1.2 * math.sin(t * 7.3 + 1.), 2.2 + .8 * n), False, True)       # las sombras respiran
    P['m_brasa'].set_scalar_parameter_value('Intensidad', 9. * E['brasa'])
    P['brasa'].set_actor_hidden_in_game(E['brasa'] <= 0.)
    if P.get('haz') and (F != E['foco'] or F[0] < .99):
        z = E['cono'] = E['cono'] or (P['haz'].get_editor_property('inner_cone_angle'), P['haz'].get_editor_property('outer_cone_angle'))
        P['haz'].set_outer_cone_angle(z[1] * max(.2, F[0]))
        P['haz'].set_inner_cone_angle(1.)
        u = max(0., 1. - F[0]) / .6 * f                     # solo existe mientras dura eso
        P['haz'].set_visibility(u > .01)
        P['haz'].set_intensity(520. * u * (1. - math.cos(math.radians(z[1] * F[0]))) / (1. - math.cos(math.radians(z[1]))) * F[1] * (1. + .10 * n))
    E['foco'] = [m if abs(m - x) < .004 else x for x, m in zip(F, E['meta'])]
    E['fuerza'] = f


def iniciar():
    B.enganchar('candil', cuadro, lambda: E.update(LIMPIO, res=[0.] * 4, viento=[0., 0.]))

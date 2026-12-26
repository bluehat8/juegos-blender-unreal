"""Linterna de mano: se prende y se apaga con F (o Y en el mando), también bajo el agua.
La luz y el cartel son actores del mapa (etiquetas «linterna» y «aviso», los crea el importador); acá se cuelgan de la cámara.
El cartel aparece al entrar en la caja AVISO de la escena con la linterna apagada, y no molesta más si ya se vio.
"""
import math
import unreal
import juego_base as B
import juego_nado as N

ALCANCE = (1800., .975)                       # desde cuántos cm, y apuntando qué tan derecho, alumbra una cara
LUMENES, DURA, OTRA_VEZ = 520., 9., 25.       # luz; segundos que se queda el cartel; segundos afuera para que vuelva a salir
LUGAR = (24., 15., -17.)                      # la mano: adelante, a la derecha y abajo de los ojos (cm)
AVISO = {}                                    # caja: [x0,x1,y0,y1,z0,z1] en metros de Blender; buceando: solo si está nadando
LIMPIO = dict(w=None, luz=None, cartel=None, mat=None, on=False, tecla=False, fuerza=0., muerta=0., total=0., meta=(1., 1.), foco=[1., 1.], cono=None, op=0., aviso='listo', t=0., fuera=0., giro=None, reloj=0., n=0)
E = dict(LIMPIO)


def buscar(w, c):
    G, R = unreal.GameplayStatics, unreal.AttachmentRule.KEEP_RELATIVE
    a, b, cam = G.get_all_actors_with_tag(w, 'linterna'), G.get_all_actors_with_tag(w, 'aviso'), c.get_component_by_class(unreal.CameraComponent)
    if not a or not cam:
        return False
    piezas = [(a[0], unreal.Vector(*LUGAR), unreal.Rotator(0, 0, 0))]
    if b:
        piezas.append((b[0], unreal.Vector(52., 0., -15.5), unreal.MathLibrary.make_rot_from_xy(unreal.Vector(0, 1, 0), unreal.Vector(0, 0, -1))))
    for q, p, r in piezas:
        q.attach_to_component(cam, '', R, R, R, False)
        q.set_actor_relative_location(p, False, True)
        q.set_actor_relative_rotation(r, False, True)
    AVISO.clear()
    AVISO.update(B.del_mapa(w).get('aviso') or {})
    E.update(w=w, luz=a[0].get_component_by_class(unreal.SpotLightComponent))
    if b:
        b[0].set_actor_hidden_in_game(True)
        m = b[0].static_mesh_component
        E.update(cartel=b[0], mat=m.create_dynamic_material_instance(0, m.get_material(0)))
    a[0].set_actor_hidden_in_game(False)
    E['luz'].set_intensity(0.)
    E['luz'].set_visibility(False)
    return True


def asomar(y, z):
    """La mano acompaña al que se asoma."""
    if E['luz']:
        E['luz'].get_owner().set_actor_relative_location(unreal.Vector(LUGAR[0], LUGAR[1] + y, LUGAR[2] + z), False, True)


def cerrar(ancho=1., brillo=1.):
    """Estrecha el haz (ancho: parte del ángulo) y cambia lo que ilumina en su centro (brillo). Sin nada, vuelve a lo normal."""
    E['meta'] = (ancho, brillo)


def morir(s):
    """Se apaga sola s segundos, con un último amague, y vuelve si estaba prendida. Un solo destello: nada de parpadeo rápido."""
    E.update(muerta=float(s), total=float(s))


def cuadro(dt):
    w = B.mundo()
    if not w:
        if E['w'] is not None:
            E.update(LIMPIO)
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
    k = bool(B.PRUEBA.get('F')) if B.PRUEBA else bool(B.tecla(pc, 'F', 'Gamepad_FaceButton_Top'))
    if k and not E['tecla']:
        E['on'] = not E['on']
        B.sonar(w, 'A_Linterna', 2., 1. if E['on'] else .88)
    E['tecla'] = k
    meta = 1. if E['on'] else 0.
    if E['muerta'] > 0.:
        t = E['total'] - E['muerta']
        E['muerta'] -= dt
        meta *= .45 if .30 < t < .62 else 0.
    f = E['fuerza'] + (meta - E['fuerza']) * (1. - math.exp(-26. * dt))      # el filamento no es instantáneo
    f = 0. if f < .004 else f
    v = 1. - math.exp(-5. * dt)
    g = [a + (b - a) * v if abs(b - a) > .004 else b for a, b in zip(E['foco'], E['meta'])]
    if f != E['fuerza'] or g != E['foco']:
        c0 = E['cono'] = E['cono'] or (E['luz'].get_editor_property('inner_cone_angle'), E['luz'].get_editor_property('outer_cone_angle'))
        if g != E['foco']:
            E['luz'].set_outer_cone_angle(c0[1] * g[0])
            E['luz'].set_inner_cone_angle(c0[0] * g[0])
        # Va en lúmenes: con el haz más cerrado, los mismos lúmenes queman. Se reparte para que «brillo» sea lo que llega al centro.
        r = (1. - math.cos(math.radians(c0[1] * g[0]))) / (1. - math.cos(math.radians(c0[1])))
        E['luz'].set_visibility(f > 0.)
        E['luz'].set_intensity(LUMENES * f * r * g[1])
        E['fuerza'], E['foco'] = f, g
    if f > 0.:
        # La mano llega un poco tarde al girar la vista, y respira.
        r = pc.get_control_rotation()
        g = E['giro'] or [r.yaw, r.pitch]
        d = [max(-9., min(9., ((b - a + 180.) % 360. - 180.) * math.exp(-11. * dt))) for a, b in zip(g, (r.yaw, r.pitch))]
        E['giro'], t = [r.yaw - d[0], r.pitch - d[1]], E['reloj']
        E['luz'].get_owner().set_actor_relative_rotation(unreal.Rotator(0., -d[1] - 1.2 + .35 * math.sin(t * 1.3), -d[0] - 1.6 + .45 * math.sin(t * .83 + 1.)), False, True)
    else:
        E['giro'] = None
    if not AVISO or not E['cartel']:
        return
    p, a = c.get_actor_location(), AVISO['caja']
    dentro = a[0] < p.x / 100 < a[1] and a[2] < -p.y / 100 < a[3] and a[4] < p.z / 100 < a[5] and (not AVISO.get('buceando') or N.E['modo'] == 'agua')
    if dentro:
        E['fuera'] = 0.
        if E['aviso'] == 'listo':
            E.update(aviso='visto' if E['on'] else 'sale', t=0.)
    else:
        E['fuera'] += dt
        if E['aviso'] != 'listo' and E['fuera'] > OTRA_VEZ:
            E['aviso'] = 'listo'
    if E['aviso'] == 'sale':
        E['t'] += dt
        if E['on'] or E['t'] > DURA or E['fuera'] > 2.:
            E['aviso'] = 'visto'
    meta = 1. if E['aviso'] == 'sale' and E['t'] > .5 else 0.
    o = E['op'] + (meta - E['op']) * (1. - math.exp(-(3.2 if meta else 6.) * dt))
    o = 0. if o < .01 and not meta else o
    if o != E['op']:
        E['mat'].set_scalar_parameter_value('Opacidad', o * (.90 + .10 * math.sin(E['reloj'] * 2.6)))
        if (o > 0.) != (E['op'] > 0.):
            E['cartel'].set_actor_hidden_in_game(o <= 0.)
        E['op'] = o


def iniciar():
    B.enganchar('linterna', cuadro, lambda: E.update(LIMPIO))

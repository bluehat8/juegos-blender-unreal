"""Cámara de terror en primera persona: la vista tiene un cuerpo atrás.
  - Respira y tiembla apenas cuando uno está quieto; más rápido y más hondo cuanto más miedo hay.
  - Al caminar baja en cada apoyo, a la distancia de un paso de verdad (no a un ritmo fijo), y una pierna pisa más que la otra.
  - Tiene peso: se inclina al ir de costado y al girar, cabecea al arrancar y al frenar, y se hunde al caer.
  - Miedo (0 a 1): sube al acercarse algo que se detiene a mirar, o con «miedo» en un evento, y tarda en irse. Cierra un poco el campo de visión.
  - Sobresalto: sacudida corta que se apaga sola. La dispara mostrar la cara, o «susto» en un evento.
  - Mirada guiada («atrae» en un camino): lo que se detiene tira de la vista despacio. Si uno mueve el mouse, suelta.
Teclas: Q y E asomarse, X media vuelta, M intensidad (100, 50 o 0 %). Con 0 % no se mueve nada que uno no haya pedido.

Todo entra por un modificador de cámara: cambia lo que se ve, no hacia dónde se apunta. Por eso no corre la puntería, no atrasa el mouse
y la linterna, que va en la mano, no copia el cabeceo. Solo la media vuelta y la mirada guiada giran al jugador de verdad.
"""
import math
import unreal
import juego_base as B
import juego_eventos as EV
import juego_linterna as L
import juego_nado as N
import juego_pasos as P

FUERZA, MANO = float(B.DATOS.get('camara', 1.)), float(B.DATOS.get('mano', 1.))       # intensidad general; cuánto tiembla la mano
ASOMA, INCLINA, BAJA, MARGEN = 30., 8., 5., 14.                                       # asomarse: cm de costado, grados, cm que baja; cm que se queda antes de la pared
VUELTA = .40                                                                          # segundos de la media vuelta
SALIDA = dict(x=0., y=0., z=0., pitch=0., yaw=0., roll=0., fov=1.)                    # lo que se le suma a la vista en este cuadro
LIMPIO = dict(w=None, mod=None, t=0., nivel=FUERZA, m=False, pie=0., anda=0., miedo=0., base=0., trauma=0., asoma=0., lado=0., giro=0., ry=None, vf=0., caia=0.,
              z=[0., 0.], cab=[0., 0.], x=False, vuelta=None, hechos=0, mira=None, manda=0., aire=0., cuenta=0, cierra=None)
E = dict(LIMPIO, z=[0., 0.], cab=[0., 0.])


@unreal.uclass()
class CamaraTerror(unreal.CameraModifier):
    @unreal.ufunction(override=True)
    def blueprint_modify_camera(self, delta_time, view_location, view_rotation, fov):
        s = SALIDA
        a = math.radians(view_rotation.yaw)
        c, n = math.cos(a), math.sin(a)
        return (unreal.Vector(view_location.x + c * s['x'] - n * s['y'], view_location.y + n * s['x'] + c * s['y'], view_location.z + s['z']),
                unreal.Rotator(view_rotation.roll + s['roll'], view_rotation.pitch + s['pitch'], view_rotation.yaw + s['yaw']), fov * s['fov'])


def ruido(t, semilla):
    return unreal.MathLibrary.perlin_noise1d(t + semilla * 37.31)


def susto(f=.6):
    """Sobresalto de 0 a 1. Se eleva al cuadrado: lo chico casi no se nota y lo grande sacude."""
    E['trauma'] = min(1., E['trauma'] + f)
    E['cab'][1] += 26. * f * E['nivel']           # la cabeza se va para atrás
    E['base'] = max(E['base'], .8 * min(1., f * 1.4))


def asustar(m):
    """Deja el miedo en m (0 a 1); después baja solo, en medio minuto."""
    E['base'] = max(E['base'], float(m))


def suave(a, b, k, dt):
    return a + (b - a) * (1. - math.exp(-k * dt))


def resorte(q, dt, k=92., c=11.):
    q[1] += (-k * q[0] - c * q[1]) * dt
    q[0] += q[1] * dt
    if abs(q[0]) < 1e-3 and abs(q[1]) < 1e-2:
        q[0] = q[1] = 0.


def grados(a):
    return (a + 180.) % 360. - 180.


def tecla(pc, n, *mando):
    return bool(B.PRUEBA.get(n)) if B.PRUEBA else bool(B.tecla(pc, n, *mando))


def miedo(p, dt):
    """Lo que da miedo ahora: lo que anda cerca y se detiene a mirar, y lo que dejaron los eventos."""
    H = EV.E['hechos']
    if E['hechos'] > len(H):
        E['hechos'] = 0
    for n in H[E['hechos']:]:
        q = EV.E['ev'].get(n) or {}
        if n.startswith('cara:'):
            susto(.6)
        if q.get('susto'):
            susto(float(q['susto']))
        if q.get('miedo'):
            asustar(q['miedo'])
    E['hechos'] = len(H)
    E['base'] = max(0., E['base'] - dt / 30.)
    v = E['base']
    for c in EV.E['cam'].values():
        k = float(c.q.get('miedo', 1. if c.q.get('para') else 0.))
        if k and c.estado == 'anda' and c.visible():
            d = (c.en(c.s) - p).length()
            v = max(v, k * max(0., min(1., (1900. - d) / 1300.)) * (1. if c.fase in ('para', 'cara') else .65))
    E['miedo'] = suave(E['miedo'], v, 1.5 if v > E['miedo'] else .22, dt)            # sube en un par de segundos y tarda en irse


def guiar(c, pc, r, dt):
    """Lo que se detiene a mirar tira de la vista, despacio y solo si el jugador no está moviendo el mouse."""
    m = E['mira']
    E['manda'] = 1.2 if m and (abs(grados(r.yaw - m[0])) > .12 or abs(grados(r.pitch - m[1])) > .12) else max(0., E['manda'] - dt)
    E['mira'] = (r.yaw, r.pitch)
    if E['manda'] or not E['nivel']:
        return
    for q in EV.E['cam'].values():
        f = float(q.q.get('atrae', 0.))
        p = q.cara() if f and q.fase == 'para' and .3 < q.t < 4.5 else None
        if p:
            d = unreal.MathLibrary.find_look_at_rotation(ojos(c), p)
            a, b = grados(d.yaw - r.yaw), grados(d.pitch - r.pitch)
            if 1.5 < math.hypot(a, b) and abs(a) < 55.:
                v = 15. * f * min(1., (q.t - .3) / .8) * dt
                a, b = (max(-v, min(v, x * 1.6 * dt)) for x in (a, b))
                pc.set_control_rotation(unreal.Rotator(0., r.pitch + b, r.yaw + a))
                q = pc.get_control_rotation()
                E['mira'] = (q.yaw, q.pitch)


def ojos(c):
    k = c.get_component_by_class(unreal.CameraComponent)
    return k.get_world_location() if k else c.get_actor_location() + unreal.Vector(0, 0, 64.)


def asomar(w, c, pc, r, dt, puede):
    q = (tecla(pc, 'E', 'Gamepad_RightTrigger') - tecla(pc, 'Q', 'Gamepad_LeftTrigger')) if puede else 0
    d = float(q) * ASOMA
    if d:
        a, o = math.radians(r.yaw), ojos(c)
        s = 1. if d > 0 else -1.
        n = unreal.Vector(-math.sin(a) * s, math.cos(a) * s, 0.)
        h = B.rayo(w, c, o, o + n * (ASOMA + MARGEN))
        if h:                                      # la cabeza no atraviesa la pared
            d = s * max(0., min(ASOMA, (h[0] - o).length() - MARGEN))
    E['asoma'] = suave(E['asoma'], d, 7., dt)
    if abs(E['asoma']) < .02 and not d:
        E['asoma'] = 0.
    if L.E['luz'] and E['aire'] != E['asoma']:     # la mano acompaña: si no, la luz se queda detrás de la esquina
        L.E['luz'].get_owner().set_actor_relative_location(unreal.Vector(L.LUGAR[0], L.LUGAR[1] + E['asoma'], L.LUGAR[2] - BAJA * abs(E['asoma']) / ASOMA), False, True)
        E['aire'] = E['asoma']


def media_vuelta(pc, r, dt, puede):
    x = tecla(pc, 'X', 'Gamepad_RightThumbstick')
    if x and not E['x'] and puede and not E['vuelta']:
        E['vuelta'] = [0., 0.]
    E['x'] = x
    v = E['vuelta']
    if not v:
        return 0.
    v[0] = min(1., v[0] + dt / VUELTA)
    g = 180. * v[0] * v[0] * (3. - 2. * v[0])
    pc.set_control_rotation(unreal.Rotator(0., r.pitch * (1. - .25 * v[0]) if abs(r.pitch) < 180. else r.pitch, r.yaw + g - v[1]))
    v[1] = g
    q = pc.get_control_rotation()
    E['mira'] = (q.yaw, q.pitch)
    n = math.sin(math.pi * v[0])
    if v[0] >= 1.:
        E['vuelta'] = None
    return n


def cuadro(dt):
    w = B.mundo()
    if not w:
        if E['w'] is not None:
            E.update(LIMPIO, z=[0., 0.], cab=[0., 0.])
        return
    c, pc = B.jugador(w)
    if not c or not pc:
        return
    if E['w'] is not w:
        g = unreal.GameplayStatics.get_player_camera_manager(w, 0)
        if not g:
            return
        E.update(LIMPIO, z=[0., 0.], cab=[0., 0.], w=w, nivel=E['nivel'], hechos=len(EV.E['hechos']), mod=g.add_new_camera_modifier(CamaraTerror))
    if pc.get_view_target() != c:                  # una cámara fija: que no se mueva
        SALIDA.update(x=0., y=0., z=0., pitch=0., yaw=0., roll=0., fov=1.)
        return
    dt = min(dt, .05)
    k = tecla(pc, 'M')
    if k and not E['m']:
        E['nivel'] = {FUERZA: FUERZA * .5, FUERZA * .5: 0.}.get(E['nivel'], FUERZA or 1.)
    E['m'] = k
    m, p, r, n = c.character_movement, c.get_actor_location(), pc.get_control_rotation(), E['nivel']
    v, a = m.velocity, math.radians(r.yaw)
    ad, la = v.x * math.cos(a) + v.y * math.sin(a), -v.x * math.sin(a) + v.y * math.cos(a)
    rap, piso, agua = math.hypot(ad, la), m.movement_mode == unreal.MovementMode.MOVE_WALKING, N.E['modo'] != 'tierra'

    miedo(p, dt)
    f = E['miedo']
    guiar(c, pc, r, dt)
    vuelta = media_vuelta(pc, pc.get_control_rotation(), dt, piso)
    asomar(w, c, pc, r, dt, piso and rap < N.PASO * 1.15)

    # Paso: más largo cuanto más rápido, como el de una persona. En los enteros apoya el pie.
    E['anda'] = suave(E['anda'], min(1.7, rap / max(N.PASO, 1.)) if piso and rap > 15. else 0., 7., dt)
    if piso and rap > 15.:
        x = rap * dt / (60. + .16 * rap)
        E['pie'] += x
        k = int(E['pie'] + .5 * x)                   # el apoyo suena en el cuadro más cercano a cuando la vista llega abajo
        if k != E['cuenta']:
            E.update(cuenta=k)
            P.pisar(w, c, (.34 + .30 * rap / max(N.PASO, 1.)) * (1.12 if k % 2 else .90), .95 if k % 2 else 1.03)
        E['cierra'] = .15
    elif E['cierra'] is not None:
        E['cierra'] -= dt
        if E['cierra'] <= 0.:                        # al parar, el pie que quedó atrás se junta con el otro
            if piso and E['pie'] - E['cuenta'] > .2:
                P.pisar(w, c, .30, 1.05)
                E['z'][1] -= 7.
                E['pie'] = float(E['cuenta'] + 1)
                E['cuenta'] += 1
            E['cierra'] = None
    q, i = E['anda'] * (1. + .25 * f), 2. * math.pi * E['pie']
    pesa = 1.18 if int(E['pie'] + .5) % 2 else .86                                   # una pierna pisa más que la otra: parejo parece una máquina
    baja = -.5 * (math.cos(i) + .28 * math.cos(2. * i))
    paso = dict(z=1.75 * q * pesa * baja, y=1.15 * q * math.sin(i / 2.), roll=.34 * q * math.sin(i / 2.), pitch=.24 * q * pesa * math.cos(i - .7), yaw=.16 * q * math.sin(i / 2. + .6))

    # Peso: cabeceo al arrancar y frenar, golpe al caer, inclinación al ir de costado y al girar.
    if piso:
        if E['caia'] < -180.:
            E['z'][1] += max(-105., E['caia'] * .13)
            E['cab'][1] -= min(24., -E['caia'] * .03)
            P.pisar(w, c, min(1.1, .5 - E['caia'] / 900.), .86)
        E['cab'][1] += max(-14., min(14., (ad - E['vf']) * .042))
    E['vf'], E['caia'] = ad, 0. if piso or agua else v.z
    resorte(E['z'], dt)
    resorte(E['cab'], dt)
    g = grados(r.yaw - E['ry']) / max(dt, 1e-3) if E['ry'] is not None and not E['vuelta'] else 0.
    E['ry'] = pc.get_control_rotation().yaw
    E['lado'] = suave(E['lado'], max(-1.4, min(1.4, la / max(N.PASO, 1.))) if piso else 0., 4., dt)
    E['giro'] = suave(E['giro'], max(-1., min(1., g / 170.)), 5., dt)

    # Respiración: sube más rápido de lo que baja. Con miedo se acorta y se agranda.
    E['t'] += dt * (.23 + .30 * f + .10 * min(1., E['anda']))
    h = 0. if agua else (.30 + .55 * f) * (1. - .45 * min(1., E['anda']))
    s = math.sin(2. * math.pi * E['t'] + .45 * math.sin(2. * math.pi * E['t']))
    # La mano: ruido lento siempre, y un temblor fino que solo aparece con miedo.
    t = unreal.GameplayStatics.get_real_time_seconds(w)
    mano, fino = MANO * (.26 + .20 * f) * (1.4 if agua else 1.), MANO * .085 * max(0., f - .35)
    E['trauma'] = max(0., E['trauma'] - dt * .95)
    e = E['trauma'] ** 2

    asoma = E['asoma'] / ASOMA
    SALIDA.update(
        x=0., y=n * paso['y'] + E['asoma'], z=n * (paso['z'] + E['z'][0] + .75 * h * s - 2.6 * vuelta) - BAJA * abs(asoma),
        pitch=n * (paso['pitch'] + E['cab'][0] + .62 * h * s + mano * ruido(t * .42, 1) + fino * ruido(t * 6.5, 2) + 3.4 * e * ruido(t * 9., 3) - 1.6 * vuelta),
        yaw=n * (paso['yaw'] + 1.15 * mano * ruido(t * .35, 4) + fino * ruido(t * 6., 5) + 3.4 * e * ruido(t * 9., 6)),
        roll=n * (paso['roll'] + .75 * E['lado'] + 1.1 * E['giro'] + .8 * mano * ruido(t * .30, 7) + 2.4 * e * ruido(t * 8., 8) + 2.2 * vuelta) + INCLINA * asoma,
        fov=1. - n * (.075 * f + .012 * f * s))


def al_fallar():
    E.update(LIMPIO, z=[0., 0.], cab=[0., 0.])
    SALIDA.update(x=0., y=0., z=0., pitch=0., yaw=0., roll=0., fov=1.)


def iniciar():
    B.enganchar('camara', cuadro, al_fallar)

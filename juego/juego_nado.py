"""Nado y buceo con física real, y paso de caminata.
Unreal pone el volumen de agua, los choques y la gravedad; acá se suman las fuerzas del cuerpo, en unidades del SI:
  - Empuje de Arquímedes: densidad del agua (1000; 1025 en el mar) por el volumen sumergido. Los pulmones se comprimen
    con la presión (ley de Boyle): cerca de la superficie se flota, y a unos 6 m se empieza a hundir.
  - Arrastre cuadrático, ½·ρ·Cd·A·v²: la velocidad máxima no está fijada, sale del equilibrio con el empuje.
  - Masa añadida: el agua que se acelera junto con el cuerpo.
  - Brazadas: la fuerza va por pulsos, en las fases en que el cuerpo empuja de verdad, y la animación la sigue.
Controles: WASD nada hacia donde se mira, Espacio sube, C o Ctrl baja, Mayús más fuerte. Para salir, avanzar contra el borde.
Cualquier PhysicsVolume con water_volume sirve. Etiquetas del volumen: «mar», «sup:cm» (túnel: la superficie está en
otro lado) y «aire:m» (arriba hay aire a presión, como en una campana de buceo).
Animaciones opcionales en Personaje/: A_Nado_Braza, A_Nado_Crol y A_Nado_Flota. Si no están, se nada igual.
"""
import math
import unreal
import juego_base as B

G = 9.80665
MASA, PULMON, TEJIDO = 75., .0060, .07115          # kg; m³ de aire con los pulmones llenos; m³ del resto del cuerpo
CDA_NADA, CDA_QUIETO, MASA_AGUA = .070, .21, .12   # m² de Cd·A estirado y vertical; fracción de masa añadida
FUERZA, FUERZA_MAX, BRAZADA = 70., 138., 1.35      # N de empuje medio, normal y con Mayús; segundos por brazada
ALTO, BAJO = 96., 46.                              # media altura de la cápsula caminando y nadando (cm)
OJOS_FLOTA, OJOS_BUCEA = 52., 12.                  # altura de los ojos sobre el centro, flotando y buceando (cm)
BORDE_MAX, RADIO = 85., 38.                        # borde más alto al que se puede trepar desde el agua; radio del cuerpo (cm)
PASO, APURO, ACEL = float(B.DATOS.get('paso', 200)), float(B.DATOS.get('apuro', 380)), 900.   # cm/s y cm/s²
ABISMO = float(B.DATOS.get('abismo', -4500))       # cota (cm) por debajo de la que se vuelve al último lugar firme
CLIPS = dict(braza=('A_Nado_Braza', 1.3333, BRAZADA), crol=('A_Nado_Crol', 1.2, 1.10), flota=('A_Nado_Flota', 2., 2.1))   # duración, y ciclo en el agua (s)
CAM_SUBE, CAM_ATRAS, FOV_AGUA = 7., 9., 90.        # al nadar la cámara se corre un poco, para que se vean los brazos

A = dict(clip=None, mont=None, cab=0., cam=0.)
E = dict(modo='tierra', fase=0., off=0., trepa=None, t=0., firme=None, tf=0., aire=0., paso=PASO, w=None)
M = {}               # medidas del personaje, tomadas del que tenga puesto el juego
DATOS = {}           # lo último que se calculó, para las pruebas


def medir(c):
    cam, p, f = c.get_component_by_class(unreal.CameraComponent), c.get_actor_location(), c.get_actor_forward_vector()
    r, h = c.mesh.get_editor_property('relative_location'), c.mesh.get_socket_location('head')
    M.update(malla=(r.x, r.y, r.z), giro=c.mesh.get_editor_property('relative_rotation'),
             cabeza=((h.x - p.x) * f.x + (h.y - p.y) * f.y - r.x, h.z - p.z - r.z))
    if cam:
        q = cam.get_editor_property('relative_location')
        M.update(cam=(q.x, q.y, q.z), ojos=cam.get_world_location().z - p.z, fov=cam.get_editor_property('first_person_field_of_view'))
    else:
        M.update(cam=(0., 0., 0.), ojos=64., fov=70.)


def agua(c):
    """Volumen de agua en el que está el centro del cuerpo: (cota de la superficie en cm, densidad) o None."""
    v = c.capsule_component.get_physics_volume()
    if not v or not v.get_editor_property('water_volume'):
        return None
    t, (o, e) = B.etiquetas(v), v.get_actor_bounds(False)
    E['aire'] = float(t.get('aire', 0.))
    return float(t['sup']) if 'sup' in t else o.z + e.z, 1025. if 'mar' in t else 1000.


def entradas(pc):
    if B.PRUEBA:
        return [B.PRUEBA.get(k, 0.) for k in ('avance', 'lado', 'sube', 'fuerte')]
    k = B.tecla
    a = k(pc, 'W', 'Up') - k(pc, 'S', 'Down') + B.eje(pc, 'Gamepad_LeftY')
    l = k(pc, 'D', 'Right') - k(pc, 'A', 'Left') + B.eje(pc, 'Gamepad_LeftX')
    s = k(pc, 'SpaceBar', 'Gamepad_FaceButton_Bottom') - k(pc, 'C', 'LeftControl', 'Gamepad_FaceButton_Right')
    return [max(-1., min(1., v)) for v in (a, l, s)] + [k(pc, 'LeftShift', 'Gamepad_LeftThumbstick')]


def loma(x, c, a):
    d = abs((x - c + .5) % 1. - .5)
    return .5 + .5 * math.cos(math.pi * d / a) if d < a else 0.


def impulso(f):
    # Parte del empuje medio que toca en cada momento del ciclo (el promedio es 1).
    if A['clip'] == 'crol':
        return 1. + .22 * math.cos(4 * math.pi * (f - .42))             # una tracción de cada brazo
    return .55 + 1.4 * loma(f, .23, .15) + 2.4 * loma(f, .66, .10)      # braza: tracción, y después la patada


def fuerzas(v, dir, prof, sup, rho, fuerte, dt):
    """v en m/s y dir unitario; prof: metros del centro bajo la superficie. Devuelve la velocidad nueva."""
    presion = max(0., prof) + E['aire']
    vol = TEJIDO + PULMON / (1. + presion * rho * G / 101325.)
    hundido = max(0., min(1., .5 + prof / (2. * BAJO * .01)))
    empuje = rho * vol * hundido * G
    q = math.sqrt(sum(a * a for a in dir))
    cda = CDA_NADA if q > .1 else CDA_QUIETO
    E['fase'] = (E['fase'] + dt / (CLIPS['crol'][2] if A['clip'] == 'crol' else BRAZADA * (.80 if fuerte else 1.))) % 1. if q > .1 else 0.
    f = (FUERZA_MAX if fuerte else FUERZA) * impulso(E['fase']) * min(1., q)
    F = [f * a / max(q, 1e-6) * hundido for a in dir]                   # fuera del agua los brazos no empujan
    F[2] += empuje - MASA * G
    m = MASA * (1. + MASA_AGUA * hundido)
    s = math.sqrt(sum(a * a for a in v))
    k = .5 * rho * cda * hundido * s / m
    DATOS.update(prof=round(prof, 2), empuje_N=round(empuje), peso_N=round(MASA * G), vel=round(s, 2), pulmon_L=round((vol - TEJIDO) * 1000, 2))
    return [(a + b / m * dt) / (1. + k * dt) for a, b in zip(v, F)]     # arrastre implícito: estable con cualquier cantidad de cuadros


def malla(c, off):
    # El cuerpo gira alrededor de la cabeza: se inclina hacia donde nada sin que la vista se mueva.
    a = math.radians(A['cab'])
    k, s, (x, z), (mx, my, mz) = math.cos(a), math.sin(a), M['cabeza'], M['malla']
    off -= CAM_SUBE * A['cam']
    c.mesh.set_relative_location_and_rotation(unreal.Vector(mx + x - (x * k - z * s), my, mz + off + z - (x * s + z * k)),
                                              unreal.MathLibrary.compose_rotators(M['giro'], unreal.Rotator(0., A['cab'], 0.)), False, True)


def animar(c, dt, clip, cab=0.):
    """Elige el estilo, lo mezcla con el anterior y corrige su ritmo para que siga a la fase de la fuerza."""
    ai = c.mesh.get_anim_instance()
    if ai and clip != A['clip']:
        if clip:
            n, dur, _ = CLIPS[clip]
            s = B.recurso('Personaje/' + n)
            A['mont'] = ai.play_slot_animation_as_dynamic_montage(s, 'DefaultSlot', .38, .45, 1., 9999, -1., E['fase'] * dur if clip != 'flota' else 0.) if s else None
        elif A['mont']:
            ai.montage_stop(.45, A['mont'])
            A['mont'] = None
        A['clip'] = clip
    if ai and A['mont']:
        n, dur, cic = CLIPS[A['clip']]
        rit = dur / cic
        if A['clip'] != 'flota':
            e = (E['fase'] - ai.montage_get_position(A['mont']) / dur + .5) % 1. - .5
            rit = dur / (cic * (.80 if A['clip'] == 'braza' and E.get('fuerte') else 1.)) * (1. + max(-.35, min(.35, 2. * e)))
            DATOS['desfase'] = round(e, 3)
        ai.montage_set_play_rate(A['mont'], rit)
    a0, b0 = A['cab'], A['cam']
    A['cab'] += ((cab if A['mont'] else 0.) - A['cab']) * (1. - math.exp(-3. * dt))
    A['cam'] += ((1. if A['mont'] else 0.) - A['cam']) * (1. - math.exp(-4. * dt))
    if not A['mont'] and abs(A['cab']) < .2 and A['cam'] < .004:
        A['cab'] = A['cam'] = 0.
    if a0 == A['cab'] and b0 == A['cam']:
        return False
    cam, k = c.get_component_by_class(unreal.CameraComponent), A['cam']
    if cam:
        cam.set_relative_location(unreal.Vector(M['cam'][0] + CAM_SUBE * k, M['cam'][1] - CAM_ATRAS * k, M['cam'][2]), False, True)
        B.pon(cam, 'first_person_field_of_view', M['fov'] + (FOV_AGUA - M['fov']) * k)
    return True


def capsula(c, h):
    c.capsule_component.set_capsule_half_height(h, True)


def entrar(w, c, m):
    v = m.velocity
    E.update(modo='agua', fase=0.)
    capsula(c, BAJO)
    # gravity_scale 0: el peso ya está en la suma de fuerzas. Compensar la gravedad del motor deja un error que hunde a quien flota.
    for k, x in dict(gravity_scale=0., buoyancy=0., max_acceleration=0., max_swim_speed=1500., braking_deceleration_swimming=0.).items():
        B.pon(m, k, x)
    B.sonar(w, 'A_Chapuzon', min(1., .25 + abs(v.z) / 900.))


def salir(c, m):
    # Vuelve a la cápsula de pie sin que la vista pegue un salto.
    p = c.get_actor_location()
    capsula(c, ALTO)
    c.set_actor_location(unreal.Vector(p.x, p.y, p.z + ALTO - BAJO), False, True)
    E['off'] -= ALTO - BAJO
    for k, x in dict(max_acceleration=ACEL, buoyancy=1., gravity_scale=1.).items():
        B.pon(m, k, x)
    E.update(modo='tierra', trepa=None)


def borde(w, c, p, f, sup):
    """Busca un borde firme delante, a la altura de los brazos, con lugar arriba para el cuerpo: (cota, cuánto avanzar)."""
    for d in (40., 62., 85.):
        x, y = p.x + f[0] * d, p.y + f[1] * d
        r = B.rayo(w, c, unreal.Vector(x, y, sup + BORDE_MAX + 60.), unreal.Vector(x, y, sup - 25.))
        if r and r[1].z > .7 and r[0].z <= sup + BORDE_MAX and not B.rayo(w, c, unreal.Vector(x, y, r[0].z + 8.), unreal.Vector(x, y, r[0].z + 2 * ALTO - 6.)):
            z = r[0].z + 50.
            h = B.rayo(w, c, unreal.Vector(p.x, p.y, z), unreal.Vector(p.x + f[0] * (d + 8. + RADIO), p.y + f[1] * (d + 8. + RADIO), z))
            if not h:
                return r[0].z, d + 8.
            l = math.hypot(h[0].x - p.x, h[0].y - p.y) - RADIO          # hay una pared pegada al borde: se para antes, o no se trepa
            if l >= d - 22.:
                return r[0].z, l
    return None


def caminar(pc, m, dt):
    # El cambio de paso es gradual: nadie arranca a correr de golpe.
    fu = B.PRUEBA.get('fuerte', 0.) if B.PRUEBA else B.tecla(pc, 'LeftShift', 'Gamepad_LeftThumbstick')
    E['paso'] += ((APURO if fu else PASO) - E['paso']) * (1. - math.exp(-4. * dt))
    if abs(m.get_editor_property('max_walk_speed') - E['paso']) > .5:
        B.pon(m, 'max_walk_speed', E['paso'])
    if m.get_editor_property('max_acceleration') != ACEL:
        B.pon(m, 'max_acceleration', ACEL)
        B.pon(m, 'braking_deceleration_walking', ACEL)


def trepar(c, m, dt):
    # Sube a pulso hasta el borde (1,2 m/s) y se para arriba.
    q, p = E['trepa'], c.get_actor_location()
    B.pon(m, 'velocity', unreal.Vector(0, 0, 0))
    if p.z < q['z'] - .5:
        c.set_actor_location(unreal.Vector(p.x, p.y, min(q['z'], p.z + 120. * dt)), False, True)
    elif q['x'] < q['d']:
        d = min(130. * dt, q['d'] - q['x'])
        q['x'] += d
        c.set_actor_location(unreal.Vector(p.x + q['f'][0] * d, p.y + q['f'][1] * d, p.z), False, True)
    else:
        salir(c, m)
        m.set_movement_mode(unreal.MovementMode.MOVE_WALKING)
        return
    animar(c, dt, None)
    E['off'] += ((OJOS_FLOTA - M['ojos']) - E['off']) * (1. - math.exp(-4. * dt))
    malla(c, E['off'])


def cuadro(dt):
    w = B.mundo()
    if not w:
        if E['w'] is not None:
            E.update(modo='tierra', off=0., trepa=None, firme=None, t=0., tf=0., w=None)
            A.update(clip=None, mont=None, cab=0., cam=0.)
            M.clear()
        return
    c, pc = B.jugador(w)
    if not c or not pc:
        return
    E['w'], m = w, c.character_movement
    dt = min(unreal.GameplayStatics.get_world_delta_seconds(w), .05)
    if dt <= 0:
        return
    E['t'] += dt
    if not M:
        if E['t'] < .6:
            return
        medir(c)
    # Red de seguridad: recuerda el último lugar firme y vuelve ahí si el cuerpo cae al vacío.
    if c.get_actor_location().z < ABISMO and E['firme']:
        capsula(c, ALTO)
        for k, x in dict(velocity=unreal.Vector(0, 0, 0), gravity_scale=1., max_acceleration=ACEL).items():
            B.pon(m, k, x)
        c.set_actor_location(E['firme'], False, True)
        m.set_movement_mode(unreal.MovementMode.MOVE_WALKING)
        E.update(modo='tierra', trepa=None, off=0.)
        malla(c, 0.)
        return
    if E['modo'] == 'tierra' and E['t'] - E['tf'] > 1. and m.movement_mode == unreal.MovementMode.MOVE_WALKING:
        E['tf'], E['firme'] = E['t'], c.get_actor_location()
    if E['modo'] == 'trepa':
        return trepar(c, m, dt)
    nada = m.movement_mode == unreal.MovementMode.MOVE_SWIMMING
    a = agua(c) if nada or E['modo'] == 'agua' else None
    if E['modo'] == 'tierra' and nada:
        entrar(w, c, m)
    elif E['modo'] == 'agua' and not nada:
        # Un salto puede sacar el centro del agua un instante: solo se sale al hacer pie.
        if m.movement_mode == unreal.MovementMode.MOVE_WALKING:
            salir(c, m)
        else:
            B.pon(m, 'gravity_scale', 1.)
        return
    if E['modo'] == 'tierra':
        caminar(pc, m, dt)
        mov = (A['clip'] or A['cam'] or A['cab']) and animar(c, dt, None)
        if abs(E['off']) > .1:
            E['off'] *= math.exp(-9. * dt)
            malla(c, E['off'])
        elif E['off'] or mov:
            E['off'] = 0.
            malla(c, 0.)
        return
    if not a:
        return
    B.pon(m, 'gravity_scale', 0.)
    sup, rho = a
    p, r = c.get_actor_location(), pc.get_control_rotation()
    prof = (sup - p.z) / 100.
    av, la, su, fu = entradas(pc)
    if 'cabeceo' in B.PRUEBA:
        r = unreal.Rotator(0., B.PRUEBA['cabeceo'], B.PRUEBA.get('giro', r.yaw))
        pc.set_control_rotation(r)
    ya, pi = math.radians(r.yaw), math.radians((r.pitch + 180.) % 360. - 180.)
    f, cp, sp = (math.cos(ya), math.sin(ya)), math.cos(pi), math.sin(pi)
    # A flor de agua, mirando casi al frente, se nada por la superficie en vez de hundirse o saltar.
    if prof < .75 and pi > -.35 and su >= 0:
        sp, cp = 0., 1.
    dir = [f[0] * cp * av - f[1] * la, f[1] * cp * av + f[0] * la, sp * av + su]
    if prof < .45 and dir[2] > 0:
        dir[2] *= max(0., prof / .45)
    s = math.sqrt(sum(q * q for q in dir))
    dir = [q / s for q in dir] if s > 1 else dir
    # Mirando claramente hacia abajo, o con la tecla de bajar, se bucea: no se trepa al borde de enfrente.
    if av > .3 and prof < 1.1 and pi > -.6 and su >= 0:
        b = borde(w, c, p, f, sup)
        if b:
            E.update(modo='trepa', trepa=dict(z=b[0] + BAJO + 3., f=f, d=b[1], x=0.))
            m.set_movement_mode(unreal.MovementMode.MOVE_FLYING)
            B.pon(m, 'velocity', unreal.Vector(0, 0, 0))
            return
    v = m.velocity
    n = fuerzas((v.x / 100., v.y / 100., v.z / 100.), dir, prof, sup, rho, fu, dt)
    B.pon(m, 'velocity', unreal.Vector(n[0] * 100., n[1] * 100., n[2] * 100.))
    flota = prof < .70 and not (av > .1 and pi < -.35) and su >= 0
    E['fuerte'], nadando = fu, s > .1
    crol = nadando and fu and flota and av > .5
    cab = math.degrees(math.atan2(dir[2], max(math.hypot(dir[0], dir[1]), 1e-3))) if nadando and not flota and av >= 0 else 0.
    animar(c, dt, 'crol' if crol else 'braza' if nadando else 'flota', max(-78., min(62., cab)))
    E['off'] += (((OJOS_FLOTA if flota else OJOS_BUCEA) - M['ojos']) - E['off']) * (1. - math.exp(-3.5 * dt))
    malla(c, E['off'])
    DATOS.update(estilo=A['clip'])


def iniciar():
    B.enganchar('nado', cuadro)

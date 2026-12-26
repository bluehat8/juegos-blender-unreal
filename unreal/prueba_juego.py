"""Corre DENTRO del juego (lo manda scripts/probar.py): usa el mismo código de nado y linterna que la persona, con las teclas simuladas.
Escribe una línea de JSON por paso; «bien: false» es una falla. Termina con «fin»."""
import builtins
import json
import math
import time
import traceback
import unreal as U
import juego_base as B
import juego_camara as CAM
import juego_eventos as EV
import juego_nado as N
import juego_pasos as PS

F = B.luz_de_mano()             # la linterna o el candil, según juego.json
G, V = U.GameplayStatics, U.Vector
J = json.load(open(JUEGO_JSON, encoding='utf-8'))
SAL = open(REGISTRO, 'w', encoding='utf-8')
T = dict(n=0, dt=0.)


def di(**k):
    SAL.write(json.dumps(k, ensure_ascii=False) + '\n')
    SAL.flush()


w = B.mundo()
MAPA = G.get_current_level_name(w, True)
ESC = J['recorrido']['siempre'] + list(J['recorrido']['cargar']) if MAPA == 'Recorrido' else [MAPA]
D = [json.load(open('%s/Escenas/%s.json' % (J['importar'], e), encoding='utf-8')) for e in ESC]
c, pc = B.jugador(w)
m = c.character_movement


def dt():
    return G.get_world_delta_seconds(w)


def pos():
    q = c.get_actor_location()
    return q.x / 100, -q.y / 100, q.z / 100


def pies():
    return pos()[2] - c.capsule_component.get_unscaled_capsule_half_height() / 100


def teclas(**k):
    B.PRUEBA.clear()
    B.PRUEBA.update(avance=0.)
    B.PRUEBA.update(k)


def espera(s, **k):
    teclas(**k)
    t = 0.
    while t < s:
        t += dt()
        yield


def llevar(x, y, z, listo, limite=60.):
    """Deja al cuerpo quieto en el aire hasta que cargue la escena y listo() devuelva algo."""
    t0, r = time.time(), None
    while time.time() - t0 < limite and not r:
        m.set_movement_mode(U.MovementMode.MOVE_FLYING)
        B.pon(m, 'velocity', V(0, 0, 0))
        c.set_actor_location(V(x * 100, -y * 100, z * 100), False, True)
        yield
        r = listo()
    return r


def aguas():
    for q in (q for d in D for q in d['aguas']):
        x0, x1, y0, y1, z0, z1 = q['caja']
        n = q['nombre']
        if q.get('tunel') or 'superficie' in q:
            di(agua=n, nota='es un túnel: se prueba con una ruta propia, buceando de punta a punta')
            continue

        def hondo():
            # El punto más hondo que tenga el agua libre encima (ni debajo de un muelle ni adentro de una piedra).
            r = []
            for i in range(1, 8):
                for j in range(1, 8):
                    X, Y = (x0 + (x1 - x0) * i / 8) * 100, -(y0 + (y1 - y0) * j / 8) * 100
                    h = B.rayo(w, c, V(X, Y, z1 * 100 + 200), V(X, Y, z0 * 100 - 100))
                    if h:
                        r.append((h[0].z / 100, X / 100, -Y / 100))
            return min(r) if r and min(r)[0] < z1 - 1. else None
        h = yield from llevar((x0 + x1) / 2, (y0 + y1) / 2, z1 + 1.6, hondo)
        if not h:
            di(agua=n, bien=False, paso='fondo', nota='no encontré fondo a más de 1 m: revisar que el lecho esté dentro de la caja del agua')
            continue
        suelo, x, y = h
        c.set_actor_location(V(x * 100, -y * 100, z1 * 100 + 160), False, True)
        m.set_movement_mode(U.MovementMode.MOVE_FALLING)
        bajo = t = 0.
        for _ in espera(24.):                      # con física real, después de zambullirse se vuelve despacio a la superficie
            t += dt()
            bajo = max(bajo, z1 - pos()[2])
            if t > 3. and N.E['modo'] == 'agua' and N.DATOS.get('prof', 9) < .8:
                break
            yield
        di(agua=n, paso='flota', bien=N.E['modo'] == 'agua' and N.DATOS.get('prof', 9) < .8, se_hundio_m=round(bajo, 2), vuelve_en_s=round(t, 1), prof=N.DATOS.get('prof'))
        t, vm = 0., 0.
        for _ in espera(12. + (z1 - suelo) * 3., avance=1., cabeceo=-85.):
            t += dt()
            vm = max(vm, -m.velocity.z / 100)
            if pies() - suelo < .15:
                break
            yield
        di(agua=n, paso='fondo', bien=pies() - suelo < .35, hondo_m=round(z1 - suelo, 2), segundos=round(t, 1), baja_max_m_s=round(vm, 2), pulmon_L=N.DATOS.get('pulmon_L'))
        t, solo = 0., False
        for _ in espera(30., cabeceo=0.):
            t += dt()
            if N.DATOS.get('prof', 9) < .6:
                solo = True
                break
            yield
        if not solo:
            for _ in espera(40., sube=1.):       # a más de unos 6 m los pulmones comprimidos ya no alcanzan: hay que nadar
                if N.DATOS.get('prof', 9) < .7:
                    break
                yield
        di(agua=n, paso='sube', bien=N.DATOS.get('prof', 9) < .8, sin_nadar=solo, segundos=round(t, 1))
        # Salida: prueba los rumbos empezando por la orilla más cercana.
        p, r = c.get_actor_location(), []
        for g in range(0, 360, 45):
            a = math.radians(g)
            k = B.rayo(w, c, V(p.x, p.y, z1 * 100 - 25), V(p.x + 6000 * math.cos(a), p.y + 6000 * math.sin(a), z1 * 100 - 25))
            r.append((math.hypot(k[0].x - p.x, k[0].y - p.y) if k else 9e9, g))
        sale = None
        for d, g in sorted(r)[:5]:
            for _ in espera(min(45., 8. + d / 60.), avance=1., cabeceo=0., giro=float(g)):
                if N.E['modo'] == 'tierra' and m.movement_mode == U.MovementMode.MOVE_WALKING:
                    sale = g
                    break
                yield
            if sale is not None:
                break
            c.set_actor_location(p, False, True)
            yield from espera(1.)
        yield from espera(1.5)
        a = pos()
        di(agua=n, paso='sale', bien=sale is not None, rumbo=sale, x=round(a[0], 2), y=round(a[1], 2), pies=round(pies(), 2))


def rutas():
    for n, R in J.get('rutas', {}).items():
        q = R[0]
        z = q[2] if len(q) > 2 else 0.
        if not (yield from llevar(q[0], q[1], z + 1., lambda: B.rayo(w, c, V(q[0] * 100, -q[1] * 100, z * 100 + 80), V(q[0] * 100, -q[1] * 100, z * 100 - 200)))):
            di(ruta=n, bien=False, nota='no hay piso donde empieza: ¿se cargó esa escena?')
            continue
        m.set_movement_mode(U.MovementMode.MOVE_FALLING)
        yield from espera(1.5)
        tt = largo = 0.
        ok = True
        for q in R[1:]:
            t = quieto = 0.
            while t < 90.:
                a = pos()
                dx, dy = q[0] - a[0], q[1] - a[1]
                dz = q[2] + .9 - a[2] if len(q) > 2 else 0.
                nada = N.E['modo'] != 'tierra'
                if math.hypot(dx, dy) < .45 and (not nada or abs(dz) < .7):
                    break
                teclas(avance=1., cabeceo=math.degrees(math.atan2(dz, max(math.hypot(dx, dy), .01))) if nada else 0., giro=-math.degrees(math.atan2(dy, dx)))
                if not nada:
                    c.add_movement_input(V(dx, -dy, 0).normal(), 1.)
                k = dt()
                t += k
                yield
                b = pos()
                s = math.dist(a, b)
                largo += s
                quieto = quieto + k if s < .002 else 0.
                if quieto > 5. or c.get_velocity().z < -1500.:         # a más de 15 m/s no baja una escalera: se cayó del mundo
                    break
            tt += t
            if quieto > 5. or t >= 90. or c.get_velocity().z < -1500.:
                a = pos()
                di(ruta=n, bien=False, trabado_en=[round(v, 2) for v in a], cayo=c.get_velocity().z < -1500., iba_a=q, modo=N.E['modo'])
                ok = False
                break
        if ok:
            di(ruta=n, bien=True, metros=round(largo, 1), segundos=round(tt, 1), media_m_s=round(largo / max(tt, .1), 2))


def linterna():
    yield from espera(1.5, F=0.)
    if F.E['on']:           # otra prueba puede haberla dejado prendida
        yield from espera(.2, F=1.)
        yield from espera(.8, F=0.)
    yield from espera(1.4, F=1.)    # el candil tarda lo que el fósforo
    di(linterna='prende', bien=bool(F.E['on']) and F.E['fuerza'] > .9, lumenes=round(F.LUMENES * F.E['fuerza']))
    yield from espera(.2, F=0.)
    yield from espera(.8, F=1.)
    yield from espera(.4, F=0.)
    di(linterna='apaga', bien=not F.E['on'] and F.E['fuerza'] < .1)
    a = B.del_mapa(w).get('aviso')
    if a and B.DATOS.get('luz') != 'candil':     # el cartel habla de la linterna
        b = a['caja']
        x, y, z = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2
        t = 0.
        while t < 3.:       # se lo sostiene ahí: en seco se caería
            c.set_actor_location(V(x * 100, -y * 100, z * 100), False, True)
            t += dt()
            yield
        di(linterna='aviso', bien=F.E['op'] > .5 or bool(a.get('buceando')) and N.E['modo'] != 'agua', opacidad=round(F.E['op'], 2), modo=N.E['modo'])


def de_cero():
    """Otra prueba pudo haber disparado eventos o hecho pasar a la carreta (que además atrae la mirada): todo vuelve al principio."""
    EV.E.update(hechos=[], cola=[])
    for q in EV.E['ev'].values():
        q.update(dentro=False, listo=False)
    for k in EV.E['cam'].values():
        if k.estado != 'quieto':
            k.quieta()
            k.estado, k.s = 'quieto', 0.
            for o in k.piezas.values():
                o[0].set_actor_hidden_in_game(not k.visible())


def zonas(L):
    """Entra a cada zona y mira si se disparó."""
    for n, q in L:
        b = q['caja']
        x, y, z = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, min((b[4] + b[5]) / 2, b[4] + 1.2)
        # Parado en el piso, no a una altura cualquiera: una caja que empieza bajo tierra lo dejaba enterrado, y Unreal lo sacaba a los empujones.
        h = B.rayo(w, c, V(x * 100, -y * 100, min(b[5], b[4] + 3.) * 100), V(x * 100, -y * 100, b[4] * 100 - 50))
        if h and h[1].z > .6:
            z = h[0].z / 100 + 1.
        t, tope = 0., 4. + float(q.get('espera', 0.))
        while t < tope and n not in EV.E['hechos']:
            c.set_actor_location(V(x * 100, -y * 100, z * 100) + (V(0, 0, 30000) if q.get('al_salir') and t > 1. else V(0, 0, 0)), False, True)
            t += dt()
            yield
        di(evento=n, bien=n in EV.E['hechos'], tardo_s=round(t, 1), nota='' if n in EV.E['hechos'] else 'espera a «%s»' % q['tras'] if q.get('tras') else '')


def encogidos(a):
    """Animales que, animados, ocupan mucho menos que su malla: están, suenan y andan, pero no se ven."""
    r = []
    for o in a:
        k = o.get_component_by_class(U.SkeletalMeshComponent)
        if k:
            H = [k.get_socket_location(k.get_bone_name(i)) for i in range(k.get_num_bones())]
            m = max(max(getattr(p, e) for p in H) - min(getattr(p, e) for p in H) for e in 'xyz')
            if m < .5 * max(o.get_actor_bounds(False)[1].to_tuple()):
                r.append('%s mide %.0f cm' % (o.get_name(), m))
    return r


def eventos():
    """Entra a cada zona, mira si se disparó, y sigue a cada cosa que recorre un camino: que ande a su velocidad, que suene y que termine como se pidió."""
    yield from espera(1.5)
    de_cero()
    # Lo que espera a que termine otra cosa («tras») se prueba al final, cuando esa cosa ya pasó.
    yield from zonas([(n, q) for n, q in EV.E['ev'].items() if not q.get('tras')])
    for n, k in EV.E['cam'].items():
        t, tope = 0., 6. + float(k.q.get('espera', 0.))
        while t < tope and k.estado == 'quieto':
            t += dt()
            yield
        if k.estado == 'quieto':        # lo arranca algo que esta prueba no provocó
            k.arrancar()
        s0, t = k.s, 0.
        yield from espera(.2)
        while t < 2.5 and k.estado == 'anda':
            t += dt()
            yield
        v = (k.s - s0) / 100 / max(t + .2, .1)
        a = [p[0] for p in k.piezas.values()]
        son = [q for q in (o.get_component_by_class(U.AudioComponent) for o in a) if q]
        chicos = encogidos(a)
        di(camino=n, bien=bool(a) and not chicos and v > .05 and (not son or any(q.is_playing() for q in son)), piezas=len(a), metros=round(k.largo / 100, 1), velocidad=round(v, 2), sonidos=len(son), suena=any(q.is_playing() for q in son), **(dict(encogidos=chicos) if chicos else {}))
        k.s = k.largo - 5.
        yield from espera(4.)
        ocultas = sum(bool(o.get_editor_property('hidden')) for o in a)
        di(camino=n, paso='final', bien=k.estado == 'fin' and ocultas == (0 if k.visible() else len(a)), ocultas=ocultas, estado=k.estado)
    yield from zonas([(n, q) for n, q in EV.E['ev'].items() if q.get('tras')])


def revela():
    """Lo que se detiene y mira: una pasada sin alumbrarlo (sigue de largo, no muestra nada) y otra con la linterna (cae la capucha, la luz se muere, desaparece y la luz vuelve)."""
    yield from espera(1.5, F=0.)
    ojos = lambda: pc.player_camera_manager.get_camera_location()
    for n, k in EV.E['cam'].items():
        if not k.q.get('revela'):
            continue
        L = [V(p[0] * 100, -p[1] * 100, p[2] * 100 + 100) for d in D for p in d.get('lugares', {}).values()]
        alto = k.en(float(k.q['para']) * 100)
        # Con un candil hay que estar cerca: además de los lugares, se prueba en un círculo alrededor.
        for g in range(0, 360, 15):
            p = alto + V(math.cos(math.radians(g)), math.sin(math.radians(g)), 0.) * .8 * min(F.ALCANCE[0], 1500.)
            h = B.rayo(w, c, p + V(0, 0, 220), p - V(0, 0, 200))
            if h and h[1].z > .8:
                L.append(h[0] + V(0, 0, 100))
        L = sorted((p for p in L if 200 < (p - alto).length() < min(1500., F.ALCANCE[0] - 60.) and not B.rayo(w, c, p + V(0, 0, 60), alto + V(0, 0, 240))), key=lambda p: (p - alto).length())
        # El cuello gira hasta «mira» para cada lado: hace falta un lugar delante, y si hay uno detrás se prueba que desde ahí no muestre nada.
        gira = lambda p: abs((math.degrees(math.atan2(p.y - alto.y, p.x - alto.x)) - k.rumbo(float(k.q['para']) * 100) + 180) % 360 - 180)
        tope = float(k.q.get('mira', 80.))
        A, L = [p for p in L if gira(p) > tope + 30], [p for p in L if gira(p) < tope - 10]
        if not L:
            di(revela=n, bien=False, nota='ningún LUGAR_ a menos de 15 m, delante de donde se detiene, la ve')
            continue

        def mirando(s, listo=lambda: False, **t):
            q = 0.
            while q < s and not listo():
                if k.cara():
                    pc.set_control_rotation(U.MathLibrary.find_look_at_rotation(ojos(), k.cara()))
                teclas(**t)
                q += dt()
                yield
        ve = lambda g: any(not p[0].get_editor_property('hidden') for p in k.piezas.values() if p[5] == g)
        son = lambda: any(q.is_playing() for q in (p[0].get_component_by_class(U.AudioComponent) for p in k.piezas.values()) if q)
        for luz in (False, True) if not A else (None, False, True):
            if F.E['on']:
                yield from espera(.2, F=1.)
                yield from espera(.2, F=0.)
            c.set_actor_location(L[0] if luz is not None else A[0], False, True)
            k.arrancar()
            k.s = float(k.q['para']) * 100 - 50.
            yield from mirando(3., lambda: k.fase == 'para', F=0.)
            yield from mirando(4.5, F=0.)
            if luz is None:
                yield from mirando(.2, F=1.)
                yield from mirando(2., F=0.)
                di(revela=n, paso='desde atrás no muestra nada', bien=k.fase == 'para' and F.E['fuerza'] > .9 and not ve('cabeza'), fase=k.fase, giro=round(k.cuello[0]), linterna=round(F.E['fuerza'], 2))
                k.s = k.largo - 5.
                k.fase = 'sigue'
                yield from espera(1.5)
                continue
            p, o = k.cara(), c.get_actor_location()
            falta = (math.degrees(math.atan2(o.y - p.y, o.x - p.x)) - k.h0 - k.cuello[0] + 180) % 360 - 180 if p else 999
            di(revela=n, paso='se detiene, calla y mira', bien=k.fase == 'para' and k.marcha < .05 and not son() and abs(falta) < 8 and ve('capucha') and not ve('cabeza'), fase=k.fase, giro=round(k.cuello[0]), le_falta=round(falta, 1))
            if not luz:
                yield from mirando(float(k.q.get('pausa', 7.)), lambda: k.fase == 'sigue', F=0.)
                yield from espera(2.)
                di(revela=n, paso='sin alumbrarla, sigue', bien=k.fase == 'sigue' and k.marcha > .8 and not ve('cabeza'), fase=k.fase)
                k.s = k.largo - 5.
                yield from espera(1.5)
                continue
            yield from mirando(.2, F=1.)
            yield from mirando(3., lambda: k.fase == 'cara', F=0.)
            yield from mirando(1., F=0.)
            di(revela=n, paso='al alumbrarla, muestra la cara', bien=k.fase == 'cara' and k.caida == 1. and k.brillo < .1 and bool(EV.E['fov']) and EV.E['fov'][1] < .8 and (ve('cabeza') or not any(q[5] == 'cabeza' for q in k.piezas.values())), fase=k.fase, linterna=round(F.E['fuerza'], 2))
            yield from espera(2.2)
            di(revela=n, paso='la linterna se muere y ya no está', bien=k.estado == 'fin' and F.E['fuerza'] < .1 and not ve('capucha'), estado=k.estado, linterna=round(F.E['fuerza'], 2))
            yield from espera(4.5)
            di(revela=n, paso='vuelve la luz', bien=F.E['fuerza'] > .9 and not EV.E['fov'], vista='normal' if not EV.E['fov'] else 'cerrada', linterna=round(F.E['fuerza'], 2))


def camara():
    """Mide lo que la cámara le suma a la vista: que se mueva, que no se pase, que la puntería no se corra y que con 0 % quede quieta."""
    g = G.get_player_camera_manager(w, 0)
    ojo = c.get_component_by_class(U.CameraComponent)
    gr = lambda a: (a + 180.) % 360. - 180.

    def medir(s, **t):
        """Corre s segundos y devuelve, por cuadro: subida, costado, cabeceo, giro y ladeo que se le sumaron a la vista."""
        teclas(**t)
        q, S = 0., []
        while q < s:
            q += dt()
            r = pc.get_control_rotation()               # las teclas simuladas solo nadan: a pie hay que empujar al cuerpo
            for k, e in (('avance', r.get_forward_vector()), ('lado', r.get_right_vector())):
                if t.get(k):
                    c.add_movement_input(V(e.x, e.y, 0.), t[k])
            yield
            a, r, k = g.get_camera_location() - ojo.get_world_location(), g.get_camera_rotation(), CAM.SALIDA
            y = math.radians(r.yaw)
            S.append((a.z, -a.x * math.sin(y) + a.y * math.cos(y), k['pitch'], k['yaw'], k['roll'], g.get_fov_angle()))
        return S
    an = lambda S, i: max(q[i] for q in S) - min(q[i] for q in S)
    red = lambda S: dict(sube_cm=round(an(S, 0), 2), costado_cm=round(an(S, 1), 2), cabeceo=round(an(S, 2), 2), giro=round(an(S, 3), 2), ladeo=round(an(S, 4), 2))
    i = D[0].get('inicio')
    if i:
        c.set_actor_location(V(i['pos'][0] * 100, -i['pos'][1] * 100, i['pos'][2] * 100 + 100), False, True)
        pc.set_control_rotation(U.Rotator(0., 0., -i.get('rumbo', 0.)))
    de_cero()
    yield from espera(2.)
    CAM.E.update(miedo=0., base=0.)
    p0, r0 = c.get_actor_location(), pc.get_control_rotation()
    S = yield from medir(6.)
    r = pc.get_control_rotation()
    di(camara='quieto, respira', bien=CAM.E['mod'] is not None and .15 < an(S, 2) < 1.6 and .1 < an(S, 0) < 2. and abs(gr(r.yaw - r0.yaw)) < .01, **red(S))

    def pasos(S):
        """Apoyos por segundo: mínimos de la altura."""
        z = [q[0] for q in S]
        return sum(1 for i in range(2, len(z) - 2) if z[i] == min(z[i - 2:i + 3]) and z[i] < sum(z) / len(z))
    yield from medir(1., avance=1.)
    S = yield from medir(4., avance=1.)
    d = (c.get_actor_location() - p0).length() / 100
    r = pc.get_control_rotation()
    A = an(S, 0)
    di(camara='caminando', bien=1.2 < A < 6. and 1.5 < pasos(S) / 4. < 2.8 and an(S, 4) < 2.5 and abs(gr(r.yaw - r0.yaw)) < .01 and 5. < d < 5. * N.PASO / 100 + 1., pasos_por_s=round(pasos(S) / 4., 2), metros=round(d, 1), se_va_la_mirada=round(gr(r.yaw - r0.yaw), 2), **red(S))
    S = yield from medir(1., avance=1., fuerte=1.)
    S = yield from medir(3., avance=1., fuerte=1.)
    di(camara='corriendo', bien=A * 1.2 < an(S, 0) < 9. and 2.2 < pasos(S) / 3. < 3.8, pasos_por_s=round(pasos(S) / 3., 2), **red(S))
    S = yield from medir(1.6)
    di(camara='al frenar, cabecea y se queda', bien=an(S, 2) > .3 and abs(S[-1][1]) < .4, **red(S))
    c.set_actor_location(p0, False, True)           # de vuelta al medio: contra una pared no se mueve y no hay nada que medir
    yield from medir(.8)
    x0 = c.get_actor_location()
    S = yield from medir(1., lado=1.)
    di(camara='de costado se inclina', bien=.4 < max(q[4] for q in S) < 3. and (c.get_actor_location() - x0).length() < N.PASO + 60., ladeo=round(max(q[4] for q in S), 2), metros=round((c.get_actor_location() - x0).length() / 100, 1))
    yield from medir(1.)

    for q, s in (('E', 1.), ('Q', -1.)):
        S = yield from medir(1.1, **{q: 1})
        T = yield from medir(1.3)
        libre = not B.rayo(w, c, ojo.get_world_location(), ojo.get_world_location() + pc.get_control_rotation().get_right_vector() * (s * 46.))
        di(camara='asomarse con ' + q, bien=(not libre or S[-1][1] * s > 24.) and abs(T[-1][1]) < 1.5, costado_cm=round(S[-1][1], 1), ladeo=round(S[-1][4], 1), vuelve_a=round(T[-1][1], 1))
    # Contra una pared: se busca una a menos de 60 cm del costado, desde cada lugar.
    mejor = None
    for p in [V(p[0] * 100, -p[1] * 100, p[2] * 100 + 100) for d in D for p in d.get('lugares', {}).values()]:
        for k in range(0, 360, 15):
            u = U.MathLibrary.get_forward_vector(U.Rotator(0., 0., float(k)))
            h = B.rayo(w, c, p + V(0, 0, 60), p + V(0, 0, 60) + u * 900.)
            if h and (mejor is None or (h[0] - p).length() < mejor[0]) and abs(h[1].z) < .2:
                mejor = ((h[0] - p).length(), h[0] - u * 50. - V(0, 0, 60), k, p)
    if mejor:
        c.set_actor_location(mejor[1], False, True)
        pc.set_control_rotation(U.Rotator(0., 0., float(mejor[2]) - 90.))
        yield from medir(1., lado=.6)               # hasta tocarla con el hombro
        yield from medir(.5)
        a, CAM.ASOMA = CAM.ASOMA, 90.               # se estira de más a propósito: tiene que frenarla la pared
        S = yield from medir(1.2, E=1)
        CAM.ASOMA = a
        o, q = ojo.get_world_location(), g.get_camera_location()
        u = (q - o).normal() if (q - o).length() > 1. else pc.get_control_rotation().get_right_vector()
        h = B.rayo(w, c, o, o + pc.get_control_rotation().get_right_vector() * 120.)
        falta = (h[0] - q).length() if h else None
        di(camara='asomarse contra la pared', bien=h is not None and 6. < falta < 22. and not B.rayo(w, c, o, q), costado_cm=round(S[-1][1], 1), queda_a_cm=falta and round(falta, 1))
        yield from medir(1.)

    a = pc.get_control_rotation().yaw
    S = yield from medir(.1, X=1)
    S = yield from medir(.7)
    b = pc.get_control_rotation().yaw
    di(camara='media vuelta', bien=abs(abs(gr(b - a)) - 180.) < 1., grados=round(abs(gr(b - a)), 1))
    CAM.susto(.7)
    S = yield from medir(1.6)
    yield from medir(1.)
    T = yield from medir(1.)
    # Cuántas veces cambia de sentido por segundo: un temblor rápido y grande marea.
    di(camara='sobresalto', bien=.8 < an(S, 2) < 6. and CAM.E['trauma'] == 0. and an(T, 2) < 1.6, **red(S))
    CAM.asustar(1.)
    yield from medir(3.)
    S = yield from medir(3.)
    di(camara='con miedo cierra la vista y respira más', bien=CAM.E['miedo'] > .6 and S[-1][5] < ojo.get_editor_property('field_of_view') * .97, miedo=round(CAM.E['miedo'], 2), campo=round(S[-1][5], 1), normal=round(ojo.get_editor_property('field_of_view'), 1), **red(S))
    CAM.E.update(miedo=0., base=0.)

    n0 = CAM.E['nivel']
    while CAM.E['nivel']:
        yield from medir(.15, M=1)
        yield from medir(.15)
    yield from medir(1.5)
    S = yield from medir(1.5, avance=1.)
    di(camara='al 0 % no se mueve', bien=an(S, 0) < .05 and max(an(S, i) for i in (2, 3, 4)) < .02, **red(S))
    yield from medir(.15, M=1)
    yield from medir(.3)
    di(camara='vuelve al 100 %', bien=CAM.E['nivel'] == n0, nivel=CAM.E['nivel'])


def pasos():
    """Cada paso suena cuando la vista llega abajo, y con el sonido de lo que se pisa."""
    g = G.get_player_camera_manager(w, 0)
    ojo = c.get_component_by_class(U.CameraComponent)
    i = D[0].get('inicio')
    if i:
        c.set_actor_location(V(i['pos'][0] * 100, -i['pos'][1] * 100, i['pos'][2] * 100 + 100), False, True)
        pc.set_control_rotation(U.Rotator(0., 0., -i.get('rumbo', 0.)))
    yield from espera(2.)

    def camina(s, fuerte=0.):
        teclas(avance=1., fuerte=fuerte)
        t, Z = 0., []
        while t < s:
            t += dt()
            r = pc.get_control_rotation().get_forward_vector()
            c.add_movement_input(V(r.x, r.y, 0.), 1.)
            yield
            Z.append((G.get_time_seconds(w), g.get_camera_location().z - ojo.get_world_location().z))
        return Z
    for nombre, f in (('caminando', 0.), ('corriendo', 1.)):
        yield from camina(1., f)
        n = len(PS.E['reg'])
        Z = yield from camina(3.5, f)
        R = PS.E['reg'][n:]
        medio = sum(z for _, z in Z) / len(Z)
        B0 = [Z[k][0] for k in range(2, len(Z) - 2) if Z[k][1] == min(z for _, z in Z[k - 2:k + 3]) and Z[k][1] < medio]
        E1 = [min(abs(a - b[0]) for b in R) * 1000 if R else 999 for a in B0]
        di(pasos=nombre, bien=bool(R) and abs(len(R) - len(B0)) <= 1 and max(E1) < 75. and all(a[1:3] != b[1:3] for a, b in zip(R, R[1:])), suenan=len(R), baja_la_vista=len(B0), desfase_ms=round(max(E1)) if E1 else None, piso=sorted({r[1] for r in R}))
    n = len(PS.E['reg'])
    yield from espera(1.5)
    di(pasos='al parar', bien=len(PS.E['reg']) - n <= 1, suenan=len(PS.E['reg']) - n)
    L = {}
    for k, p in ((k, p) for d in D for k, p in d.get('lugares', {}).items()):
        c.set_actor_location(V(p[0] * 100, -p[1] * 100, p[2] * 100 + 100), False, True)
        yield from espera(.5)
        q = PS.piso(w, c)
        L[k] = q
        falta = [x for x in range(1, PS.VARIANTES + 1) if q and not B.recurso('Sonidos/A_Paso_%s_%d' % (q, x))]
        if not q or falta:
            di(pasos='piso de ' + k, bien=False, piso=q, faltan=falta)
    di(pasos='pisos', bien=True, **L)
    # Pisos al revés: rayos hacia abajo por toda la escena; lo que se toca desde arriba tiene que mirar hacia arriba, o no deja subirse.
    b = D[0]['caja']
    malos, tocados = {}, 0
    for i in range(48):
        for j in range(48):
            x, y, z = b[0] + (b[1] - b[0]) * (i + .5) / 48, b[2] + (b[3] - b[2]) * (j + .5) / 48, b[5]
            for _ in range(6):
                r = U.SystemLibrary.line_trace_single(w, V(x * 100, -y * 100, z * 100), V(x * 100, -y * 100, b[4] * 100 - 50), U.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [c], U.DrawDebugTrace.NONE, True)
                h = r.to_tuple() if r else None
                if not h or not h[0]:
                    break
                tocados += 1
                if h[7].z < -.3:
                    n = h[10].get_owner().get_actor_label() if h[10] else '?'
                    malos[n] = malos.get(n, 0) + 1
                z = h[5].z / 100 - .02
        yield
    di(pasos='nada mira al revés', bien=tocados > 50 and sum(malos.values()) <= tocados * .002, tocados=tocados, al_reves=malos)


def guion():
    while not N.M:
        yield
    for k in QUE:
        yield from dict(aguas=aguas, rutas=rutas, linterna=linterna, eventos=eventos, revela=revela, camara=camara, pasos=pasos)[k]()
    di(fin=True, cuadros_por_segundo=round(T['n'] / max(T['dt'], 1e-6), 1), errores=B.ERRORES)


_g = guion()


def paso(delta):
    T['n'] += 1
    T['dt'] += delta
    try:
        next(_g)
        return
    except StopIteration:
        pass
    except Exception:
        di(error=traceback.format_exc())
    B.PRUEBA.clear()
    U.unregister_slate_post_tick_callback(builtins._juego_prueba)


builtins._juego_prueba = U.register_slate_post_tick_callback(paso)

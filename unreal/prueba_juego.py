"""Corre DENTRO del juego (lo manda scripts/probar.py): usa el mismo código de nado y linterna que la persona, con las teclas simuladas.
Escribe una línea de JSON por paso; «bien: false» es una falla. Termina con «fin»."""
import builtins
import json
import math
import time
import traceback
import unreal as U
import juego_base as B
import juego_eventos as EV
import juego_linterna as F
import juego_nado as N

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
        yield from llevar(q[0], q[1], z + 1., lambda: B.rayo(w, c, V(q[0] * 100, -q[1] * 100, z * 100 + 80), V(q[0] * 100, -q[1] * 100, z * 100 - 200)))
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
                if quieto > 5.:
                    break
            tt += t
            if quieto > 5. or t >= 90.:
                a = pos()
                di(ruta=n, bien=False, trabado_en=[round(v, 2) for v in a], iba_a=q, modo=N.E['modo'])
                ok = False
                break
        if ok:
            di(ruta=n, bien=True, metros=round(largo, 1), segundos=round(tt, 1), media_m_s=round(largo / max(tt, .1), 2))


def linterna():
    yield from espera(1.5, F=0.)
    yield from espera(.8, F=1.)
    di(linterna='prende', bien=bool(F.E['on']) and F.E['fuerza'] > .9, lumenes=round(F.LUMENES * F.E['fuerza']))
    yield from espera(.2, F=0.)
    yield from espera(.8, F=1.)
    yield from espera(.2, F=0.)
    di(linterna='apaga', bien=not F.E['on'] and F.E['fuerza'] < .1)
    a = B.del_mapa(w).get('aviso')
    if a:
        b = a['caja']
        x, y, z = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2
        t = 0.
        while t < 3.:       # se lo sostiene ahí: en seco se caería
            c.set_actor_location(V(x * 100, -y * 100, z * 100), False, True)
            t += dt()
            yield
        di(linterna='aviso', bien=F.E['op'] > .5 or bool(a.get('buceando')) and N.E['modo'] != 'agua', opacidad=round(F.E['op'], 2), modo=N.E['modo'])


def zonas(L):
    """Entra a cada zona y mira si se disparó."""
    for n, q in L:
        b = q['caja']
        x, y, z = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, min((b[4] + b[5]) / 2, b[4] + 1.2)
        t, tope = 0., 4. + float(q.get('espera', 0.))
        while t < tope and n not in EV.E['hechos']:
            c.set_actor_location(V(x * 100, -y * 100, z * 100) + (V(0, 0, 30000) if q.get('al_salir') and t > 1. else V(0, 0, 0)), False, True)
            t += dt()
            yield
        di(evento=n, bien=n in EV.E['hechos'], tardo_s=round(t, 1), nota='' if n in EV.E['hechos'] else 'espera a «%s»' % q['tras'] if q.get('tras') else '')


def eventos():
    """Entra a cada zona, mira si se disparó, y sigue a cada cosa que recorre un camino: que ande a su velocidad, que suene y que termine como se pidió."""
    yield from espera(1.5)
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
        di(camino=n, bien=bool(a) and v > .05 and (not son or any(q.is_playing() for q in son)), piezas=len(a), metros=round(k.largo / 100, 1), velocidad=round(v, 2), sonidos=len(son), suena=any(q.is_playing() for q in son))
        k.s = k.largo - 5.
        yield from espera(4.)
        ocultas = sum(bool(o.get_editor_property('hidden')) for o in a)
        di(camino=n, paso='final', bien=k.estado == 'fin' and ocultas == (0 if k.visible() else len(a)), ocultas=ocultas, estado=k.estado)
    yield from zonas([(n, q) for n, q in EV.E['ev'].items() if q.get('tras')])


def guion():
    while not N.M:
        yield
    for k in QUE:
        yield from dict(aguas=aguas, rutas=rutas, linterna=linterna, eventos=eventos)[k]()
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

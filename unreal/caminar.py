"""Camina el mapa como lo haría el jugador (cápsula de 76 cm × 1,92 m), desde el inicio, y dice a qué lugares se llega.
Los lugares son los vacíos LUGAR_nombre de Blender. Usarlo SIEMPRE después de agregar muebles, plantas o paredes: probar
teletransportándose esconde los pasos tapados. También avisa de rendijas en el piso.
  python sesion.py caminar:Laguna            se detiene al llegar a todos
  python sesion.py caminar:Laguna:completo   recorre todo lo pisable (varios minutos en exteriores)
"""
import heapq
import importlib
import json
import math
import sys
import time
import traceback
import unreal as U

sys.path.insert(0, SKILL + '/unreal')
import lib_unreal as L
importlib.reload(L)
L.iniciar(JUEGO_JSON, REGISTRO)
V, ND, SL = U.Vector, U.DrawDebugTrace.NONE, U.SystemLibrary
R, H, PASO, SUBE, BAJA = 37., 95., float(L.J.get('caminar_paso', 15.)), 45., 70.      # cm: cuerpo, avance, escalón que sube y que baja
TODO, LIMITE = PASOS == 'completo', 600. if PASOS == 'completo' else 150.
CHOCA, VIS = {}, {}


def celda(x, y, z):
    return round(x / PASO), round(y / PASO), round(z / 150.)


def barre(a, b):
    h = SL.capsule_trace_single_by_profile(W, a, b, R, H, 'Pawn', False, IGN, ND, True)
    t = h.to_tuple() if h else None
    return t if t and (t[0] or t[1]) else None


def anota(x, y, z, t, por):
    CHOCA[celda(x, y, z)] = '%s %s' % (por, t[9].get_actor_label() if t[9] else '-')


def piso(x, y, z):
    """Cota de los pies, o None. Prueba primero sin levantarse: debajo de una puerta no hay lugar para subir 45 cm."""
    for s in (3., 14., 26., SUBE):
        t = barre(V(x, y, z + s + H), V(x, y, z - BAJA + H))
        if not t:
            return None
        if t[1]:
            continue
        if max(t[6].z, t[7].z) >= .68:
            return t[4].z - H
        anota(x, y, z, t, 'inclinado')
        return None
    anota(x, y, z, t, 'ocupado')
    return None


def en_agua(x, y, z):
    # Con el agua por encima del pecho ya se nada: ahí no se camina.
    return any(abs(x - o.x) < e.x and abs(y - o.y) < e.y and o.z - e.z < z < o.z + e.z - 110. for o, e in AGUAS)


def recorrer(x, y, z, lugares):
    """Se expande yendo primero hacia el lugar pendiente más cercano. Devuelve los que faltan y si terminó."""
    t0, faltan = time.time(), dict(lugares)
    prio = lambda a, b, c: min((math.dist((a, b, c), q) for q in faltan.values()), default=0.)
    k = celda(x, y, z)
    VIS[k] = z
    Q = [(prio(x, y, z), k[0], k[1], z)]
    while Q and time.time() - t0 < LIMITE and (faltan or TODO):
        _, i, j, z = heapq.heappop(Q)
        x, y = i * PASO, j * PASO
        for n in [n for n, q in faltan.items() if math.hypot(q[0] - x, q[1] - y) < 90. and abs(q[2] - z) < 130.]:
            L.log('   se llega a', n, '(%.0f s)' % (time.time() - t0))
            del faltan[n]
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b, c = i + di, j + dj, round(z / 150.)
            u, d = VIS.get((a, b, c + 1)), VIS.get((a, b, c - 1))
            if (a, b, c) in VIS or u is not None and abs(u - z) < SUBE or d is not None and abs(d - z) < BAJA:
                continue
            X, Y = a * PASO, b * PASO
            p = piso(X, Y, z)
            if p is None or en_agua(X, Y, p):
                continue
            if p - z > SUBE:
                CHOCA[(a, b, c)] = 'escalón de %.0f cm' % (p - z)
                continue
            alto = max(z, p) + H + 4.
            t = barre(V(x, y, alto), V(X, Y, alto))
            if t:
                anota(X, Y, z, t, 'pared')
                continue
            VIS[(a, b, round(p / 150.))] = p
            heapq.heappush(Q, (prio(X, Y, p), a, b, p))
    return faltan, not Q or not faltan


def rendijas(limite=40.):
    """Falta el piso y a los dos lados, a menos de 40 cm, sí hay: el cuerpo pasa, pero se ve."""
    def hay(x, y, p):
        h = SL.line_trace_single_by_profile(W, V(x, y, p + 30.), V(x, y, p - 60.), 'Pawn', True, IGN, ND, True)
        return bool(h and h.to_tuple()[0])
    t0, H2, S = time.time(), [], (8, 16, 24, 32, 40)
    for (a, b, _), p in list(VIS.items()):
        if time.time() - t0 > limite:
            L.log('rendijas: revisado en parte, por tiempo')
            break
        for dx, dy in ((0, 0), (PASO / 2, PASO / 2)):
            x, y = a * PASO + dx, b * PASO + dy
            if not hay(x, y, p) and any(any(hay(x + i * u, y + i * v, p) for i in S) and any(hay(x - i * u, y - i * v, p) for i in S) for u, v in ((1, 0), (0, 1))):
                H2.append((x / 100., -y / 100., p / 100.))
    G = []
    for q in sorted(H2):
        g = next((g for g in G if any(abs(q[0] - r[0]) < .3 and abs(q[1] - r[1]) < .3 and abs(q[2] - r[2]) < .5 for r in g[-60:])), None)
        g.append(q) if g else G.append([q])
    L.log('rendijas en el piso:', len(G))
    for g in sorted(G, key=len, reverse=True)[:15]:
        L.log('   x %.2f a %.2f, y %.2f a %.2f, pies %.2f' % (min(q[0] for q in g), max(q[0] for q in g), min(q[1] for q in g), max(q[1] for q in g), g[0][2]))


try:
    L.les().load_level('%s/Mapas/%s' % (L.G['C'], ESCENA))
    W = U.get_editor_subsystem(U.UnrealEditorSubsystem).get_editor_world()
    A = L.eas().get_all_level_actors()
    # Las puertas se abren solas al jugar y acá están cerradas. Los volúmenes tampoco cuentan: se podría «caminar» sobre el agua.
    IGN = [a for a in A if any(str(t).startswith('puerta') for t in a.tags) or isinstance(a, U.Brush) or str(a.get_folder_path()) in ('Agua', 'Carga')]
    AGUAS = [a.get_actor_bounds(False) for a in A if isinstance(a, U.PhysicsVolume) and a.get_editor_property('water_volume')]
    esc = L.J['recorrido']['siempre'] + list(L.J['recorrido']['cargar']) if ESCENA == 'Recorrido' else [ESCENA]
    lug = {k: (p[0] * 100., -p[1] * 100., p[2] * 100.) for e in esc for k, p in json.load(open('%s/Escenas/%s.json' % (L.J['importar'], e), encoding='utf-8')).get('lugares', {}).items()}
    s = next(a for a in A if isinstance(a, U.PlayerStart)).get_actor_location()
    p = piso(s.x, s.y, s.z - 60.)
    if p is None:
        raise RuntimeError('en el inicio no hay piso, o está ocupado')
    t0 = time.time()
    faltan, fin = recorrer(round(s.x / PASO) * PASO, round(s.y / PASO) * PASO, p, lug)
    L.log('pisado: %d celdas en %.0f s%s. Lugares: %d de %d' % (len(VIS), time.time() - t0, '' if fin else ' (cortado por tiempo)', len(lug) - len(faltan), len(lug)))
    for n, q in faltan.items():
        k = min(VIS, key=lambda k: math.dist((k[0] * PASO, k[1] * PASO, VIS[k]), q))
        x, y, z = k[0] * PASO, k[1] * PASO, VIS[k]
        cerca = sorted({t for c, t in CHOCA.items() if abs(c[0] * PASO - x) < 120 and abs(c[1] * PASO - y) < 120 and abs(c[2] - k[2]) < 2})
        L.log('NO SE LLEGA a %s: lo más cerca es x %.2f, y %.2f, pies %.2f (a %.1f m). Lo que hay ahí: %s' % (n, x / 100, -y / 100, z / 100, math.dist((x, y, z), q) / 100, '; '.join(cerca[:6]) or 'se termina el piso'))
    rendijas()
    json.dump(dict(paso=PASO, pisa=[(a, b, round(p, 1)) for (a, b, _), p in VIS.items()]), open(REGISTRO.replace('.log', '.json'), 'w'))
    L.log('LISTO')
except Exception:
    L.log('ERROR\n' + traceback.format_exc())
L.G['log'].close()

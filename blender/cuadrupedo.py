"""Esqueleto y andar de un animal de tiro (el buey de pueblo.py). Un cuerpo de una sola pieza con patas de péndulo se ve de cartón: acá se dobla la piel.

  armar(nombre, partes, fase, renguea, etiquetas…)   piezas ya hechas, en coordenadas del animal → un esqueleto con su malla y su animación
La animación se maneja por distancia, no por tiempo: juego_eventos.py la pone en el cuadro que toca según lo que avanzó, así la pezuña apoyada no patina.
  0 … ANDA                       una zancada completa (ZANCADA metros), que cierra sobre sí misma
  ANDA … ANDA+FRENA              desde el comienzo de la zancada hasta quedar parado, con las patas donde estaban
  ANDA+FRENA … +QUIETO           parado: respira, mueve la cabeza y vuelve al mismo sitio (también es un bucle)
Con un cuerpo de una sola pieza (generado o escaneado) sin esqueleto: usar(leer(archivo.json)) pone sus medidas, y armar(nombre, [(malla, 'solo')], …) reparte los pesos solo.
Pisan de a una: atrás izquierda, adelante izquierda, atrás derecha, adelante derecha. En diagonal, de a dos, parecen de juguete.
"""
import json
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector

ZANCADA, APOYO = 1.0, .62                       # metros por zancada, y parte de ella que cada pezuña está en el suelo
ANDA, FRENA, QUIETO = 40, 26, 100               # cuadros de cada tramo
BAJA = .05                                      # cuánto cuelga el cuerpo: con las patas estiradas del todo no alcanzan a dar el paso
MEDIO = ZANCADA * APOYO / 2
FASES = (.25, .75, 0., .5)                      # adelante izq., adelante der., atrás izq., atrás der. (el orden en que las hace buey())
X = (-.80, -.42, .05, .55, .80, 1.03)           # articulaciones del espinazo: cadera, lomo, pecho, cuello, nuca, cabeza
ZX = (1.17, 1.15, 1.12, 1.15, 1.19, 1.24)
ESPINA = ('cuerpo', 'lomo', 'pecho', 'cuello1', 'cuello2', 'cabeza')
# Adelante: paleta, hombro, codo, rodilla, menudillo, punta. Atrás: cadera, babilla, corvejón, menudillo, punta.
ADE = ((.42, 1.36), (.52, 1.08), (.455, .79), (.50, .47), (.505, .145), (.57, .0))
ATR = ((-.80, 1.10), (-.72, .85), (-.885, .555), (-.855, .145), (-.79, .0))
ADE_H, ATR_H = ('paleta', 'brazo', 'ante', 'cana', 'casco'), ('muslo', 'pierna', 'cana', 'casco')
COLA = ((-1.06, 1.25), (-1.13, 1.05), (-1.135, .80), (-1.15, .55), (-1.155, .33))
NATIVO = dict(x=X, zx=ZX, hocico=(1.36, .95), patas=(ADE, ADE, ATR, ATR), y=(.135, -.135, .135, -.135), pisa=(.57, -.79), junta=.86, cola=[(x, 0., z) for x, z in COLA],
              quijada=((1.07, 1.16), (1.30, .84)), orejas=(((1.06, .095, 1.285), (1.01, .245, 1.17)), ((1.06, -.095, 1.285), (1.01, -.245, 1.17))), masca=(-8., 3.2), baja=BAJA, suelo=(0., 0., 0., 0.))
Q = NATIVO
seno = lambda f: math.sin(2 * math.pi * f)
cos = lambda f: math.cos(2 * math.pi * f)
s3 = lambda t: (lambda k: k * k * (3 - 2 * k))(min(1., max(0., t)))


def huesos():
    """nombre: (padre, cabeza, punta), en reposo."""
    H, V = {}, lambda p, y=0.: Vector((p[0], y, p[1]))
    P = list(zip(Q['x'], Q['zx'])) + [Q['hocico']]
    for i, n in enumerate(ESPINA):
        H[n] = (ESPINA[i - 1] if i else None, V(P[i]), V(P[i + 1]))
    H['quijada'] = ('cabeza', *[V(p) for p in Q['quijada']])
    for (a, b), l in zip(Q['orejas'], 'id'):
        H['oreja_' + l] = ('cabeza', Vector(a), Vector(b))
    for i in range(4):
        H['cola%d' % i] = ('cola%d' % (i - 1) if i else 'cuerpo', Vector(Q['cola'][i]), Vector(Q['cola'][i + 1]))
    for i in range(4):
        S, N, y = Q['patas'][i], ADE_H if i < 2 else ATR_H, Q['y'][i]
        for j, n in enumerate(N):
            H[n + str(i)] = (N[j - 1] + str(i) if j else 'pecho' if i < 2 else 'cuerpo', V(S[j], y), V(S[j + 1], y))
    return H


# ---------------------------------------------------------------- pesos
def _corte(v, cortes, nombres, medio):
    """Reparte entre tramos vecinos según de qué lado de cada corte (creciente) está v."""
    W = {}
    k = [s3((v - c + m) / (2 * m)) for c, m in zip(cortes, medio)]
    for i, n in enumerate(nombres):
        w = (k[i - 1] if i else 1.) * (1 - k[i] if i < len(k) else 1.)
        if w > .004:
            W[n] = w
    return W


def pesos_cuerpo(p):
    W = _corte(p.x, X[1:], ESPINA, (.16, .18, .14, .10, .05))
    # La piel de la paleta y la del anca acompañan a la pata: es lo que se ve moverse en un animal flaco.
    a, i = abs(p.y), 0 if p.y > 0 else 1
    for n, cx, cz, rx, rz, f in (('paleta%d' % i, .47, 1.22, .16, .22, .75), ('brazo%d' % i, .50, .98, .13, .16, .65), ('muslo%d' % (i + 2), -.79, 1.02, .19, .22, .65)):
        w = f * s3((a - .035) / .06) * math.exp(-((p.x - cx) / rx) ** 2 - ((p.z - cz) / rz) ** 2)
        if w > .01:
            W = {k: v * (1 - w) for k, v in W.items()}
            W[n] = w
    return W


def pesos_pata(i):
    S, N = (ADE, ADE_H) if i < 2 else (ATR, ATR_H)
    cortes = [-S[j][1] for j in range(1, len(S) - 1)]
    medio = (.05, .05, .045, .025) if i < 2 else (.07, .045, .025)
    return lambda p: _corte(-p.z, cortes, [n + str(i) for n in N], medio)


def pesos_cola(p):
    return _corte(-p.z, [-c[1] for c in COLA[1:4]], ['cola%d' % i for i in range(4)], (.08, .08, .08))


def usar(medidas=None):
    """Pone las medidas del animal que se va a armar; sin nada, vuelve a las del buey de pueblo.py."""
    global Q, HUESOS
    Q = medidas or NATIVO
    HUESOS = huesos()


def leer(archivo):
    """Medidas de un cuerpo ajeno, en sus propias coordenadas (m); «escala» las lleva a las del juego. Ver references/personajes.md."""
    q = json.loads(open(archivo, encoding='utf-8').read())
    e = q.pop('escala', 1.)
    por = lambda v: [por(x) for x in v] if isinstance(v, list) else {k: por(x) for k, x in v.items()} if isinstance(v, dict) else v * e
    return dict({k: v if k in ('junta', 'masca', 'baja') else por(v) for k, v in q.items()}, escala=e)


def retoque(p):
    """Lo que el reparto automático no sabe: la cabeza es dura, las orejas y la quijada van aparte y la cola no es anca. Devuelve (cuánto manda, {hueso: peso})."""
    r = Q['retoque']
    a, b = r['cola']
    w = s3((a - p.x) / (a - b))
    if w > 0:
        P = [Vector(c) for c in Q['cola']]
        d = [(p - (u + (v - u) * max(0., min(1., (p - u).dot(v - u) / (v - u).length_squared)))).length for u, v in zip(P, P[1:])]
        k = [math.exp(-(x - min(d)) / .035) for x in d]
        return w, {'cola%d' % i: x / sum(k) for i, x in enumerate(k)}
    a, b = r['cabeza']
    w = s3((p.x - a) / (b - a))
    if w <= 0:
        return 0., {}
    y0, y1, y2, x0, x1, z0, z1 = r['orejas']                                # centro, de dónde a dónde nace; caja en x, z
    y = p.y - y0
    o = s3((abs(y) - y1) / (y2 - y1)) if x0 < p.x < x1 and z0 < p.z < z1 else 0.
    if o:
        return max(w, o), {'oreja_' + ('i' if y > 0 else 'd'): o, 'cabeza': 1 - o}
    (ax, az), (bx, bz) = r['boca']                                          # la línea entre los dientes, desde el fondo de la boca
    l = math.hypot(bx - ax, bz - az)
    m = s3(.5 - ((p.z - az) * (bx - ax) - (p.x - ax) * (bz - az)) / l / r['labio']) * s3((p.x - Q['quijada'][0][0]) / (ax - Q['quijada'][0][0]))
    return w, {'quijada': m, 'cabeza': 1 - m}


def pesar_solo(m, e):
    """Pesos por cercanía a los huesos a través de la piel (el «calor» de Blender), y encima el retoque."""
    D = e.data.bones
    for b in D:
        b.use_deform = not b.name.startswith(('quijada', 'oreja'))
    vl = bpy.context.view_layer
    for o in vl.objects:
        o.select_set(o in (m, e))
    vl.objects.active = e
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    for b in D:
        b.use_deform = True
    G, solos = {g.index: g for g in m.vertex_groups}, 0
    for v in m.data.vertices:
        W = {G[g.group].name: g.weight for g in v.groups if g.weight > .01}
        k, R = retoque(m.matrix_world @ v.co) if 'retoque' in Q else (0., {})
        s = sum(W.values())
        solos += not s and k < 1
        W = {n: w / s * (1 - k) for n, w in W.items()} if s else {}
        for n, w in R.items():
            W[n] = W.get(n, 0.) + w * (k if s else 1.)
        W = dict(sorted(W.items(), key=lambda q: -q[1])[:6])
        for g in list(v.groups):
            G[g.group].remove([v.index])
        t = sum(W.values()) or 1.
        for n, w in (W or {'pecho': 1.}).items():
            (m.vertex_groups.get(n) or m.vertex_groups.new(name=n)).add([v.index], w / t, 'REPLACE')
    if solos:
        print('  ATENCIÓN: %d vértices sin hueso cercano' % solos)


def pesar(o, f):
    """f: un nombre de hueso o una función punto → {hueso: peso}."""
    G = {}
    for v in o.data.vertices:
        for n, w in ({f: 1.} if isinstance(f, str) else f(o.matrix_world @ v.co)).items():
            G.setdefault(n, []).append((v.index, w))
    for n, L in G.items():
        g = o.vertex_groups.get(n) or o.vertex_groups.new(name=n)
        for i, w in L:
            g.add([i], w, 'REPLACE')
    return o


# ---------------------------------------------------------------- el paso
def _gira(p, c, a):
    """Gira p alrededor de c en el plano del costado (x, z), a en radianes, del frente hacia arriba."""
    x, z = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - z * math.sin(a), c[1] + x * math.sin(a) + z * math.cos(a))


def pisada(i, f, corto=1.):
    """Dónde está la punta de la pezuña respecto del reposo, cuánto se levanta el talón (rad) y cuánto se dobla la rodilla (0 a 1)."""
    p = (f - FASES[i]) % 1.
    R = MEDIO * corto
    if p < APOYO:
        t = p / APOYO
        return MEDIO - 2 * MEDIO * t, 0., math.radians(34) * s3((t - .80) / .20) ** 1.3, 0.
    u = (p - APOYO) / (1 - APOYO)
    m = -2 * MEDIO / APOYO * (1 - APOYO)                                    # sale y llega con la velocidad del suelo: si no, da un tirón al apoyar
    h = [2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2]
    x = h[0] * -MEDIO + h[1] * m + h[2] * MEDIO + h[3] * m
    alto = (.085 if i < 2 else .060) * (.6 + .4 * corto) * math.sin(math.pi * u ** .85) ** 1.15
    talon = math.radians(np.interp(u, (0, .25, .60, .85, 1.), (34, 58, 18, -7, 0)))
    return x, alto, talon, math.sin(math.pi * min(1., u * 1.12)) ** 1.2 if u < .9 else 0.


def pata(i, x, alto, talon, dobla, baja=0., error=None):
    """Articulaciones de la pata para esa pisada, en el plano del cuerpo en reposo («baja»: lo que bajó el cuerpo)."""
    S = Q['patas'][i]
    T, r = (S[-1][0] + x, alto - baja), (S[-2][0] - S[-1][0], S[-2][1])
    F = (T[0] + r[0] * math.cos(talon) + r[1] * math.sin(talon), T[1] - r[0] * math.sin(talon) + r[1] * math.cos(talon))
    lar = [math.dist(a, b) for a, b in zip(S, S[1:])]
    if i < 2:
        H = _gira(S[1], S[0], math.radians(17) * x / MEDIO)                 # la paleta también da el paso
        k = math.radians(66) * dobla
        L = math.sqrt(lar[2] ** 2 + lar[3] ** 2 + 2 * lar[2] * lar[3] * math.cos(k))
        d = math.dist(H, F)
        if error is not None:
            error.append(max(0., d - L - lar[1]))
        d = min(d, L + lar[1] - 1e-4)
        g = math.atan2(F[1] - H[1], F[0] - H[0])
        F = (H[0] + d * math.cos(g), H[1] + d * math.sin(g))
        a = math.acos(max(-1., min(1., (lar[1] ** 2 + d * d - L * L) / (2 * lar[1] * d))))
        C = (H[0] + lar[1] * math.cos(g - a), H[1] + lar[1] * math.sin(g - a))     # el codo, hacia atrás
        g = math.atan2(F[1] - C[1], F[0] - C[0])
        a = math.acos(max(-1., min(1., (lar[2] ** 2 + L * L - lar[3] ** 2) / (2 * lar[2] * L))))
        K = (C[0] + lar[2] * math.cos(g + a), C[1] + lar[2] * math.sin(g + a))     # la rodilla, hacia adelante
        J = [S[0], H, C, K, F]
    else:
        # Babilla y corvejón se doblan juntos: en estos animales los une el mismo tendón.
        A = [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in zip(S[:3], S[1:4])]

        def cadena(q):
            J = [S[0]]
            for a, l, s in zip(A, lar, (1., -1.1, .9)):
                J.append((J[-1][0] + l * math.cos(a + s * q), J[-1][1] + l * math.sin(a + s * q)))
            return J
        d, a, b = math.dist(S[0], F), math.radians(-24), math.radians(62)
        if error is not None:
            error.append(max(0., d - math.dist(S[0], cadena(a)[-1])))
        for _ in range(26):
            m = (a + b) / 2
            a, b = (m, b) if math.dist(S[0], cadena(m)[-1]) > d else (a, m)
        J = cadena((a + b) / 2)
        g = math.atan2(F[1] - S[0][1], F[0] - S[0][0]) - math.atan2(J[-1][1] - S[0][1], J[-1][0] - S[0][0])
        J = [_gira(p, S[0], g) for p in J]
    f = J[-1]
    return J + [(f[0] - r[0] * math.cos(talon) - r[1] * math.sin(talon), f[1] + r[0] * math.sin(talon) - r[1] * math.cos(talon))]


def cuerpo(f, v, renguea):
    """Lo que hace el espinazo en la fase f. v: de 1 (andando) a 0 (parado)."""
    baja = -Q['baja'] - .012 * (1 - v)
    za, zf = v * .013 * cos(2 * (f - .31)), v * .013 * cos(2 * (f - .06))       # sube en la mitad de cada apoyo; atrás y adelante van al revés
    ya, yf = v * .022 * cos(f - .31), v * .018 * cos(f - .56)                    # se echa sobre la pata que carga
    ra, rf = v * -4.2 * cos(f - .81), v * -2.6 * cos(f - .06)                    # y la cadera cae del lado que va en el aire
    q = dict(z=baja + za, y=ya, cabeceo=math.degrees((zf - za) / 1.2), giro=math.degrees((yf - ya) / 1.2) + v * 2.2 * seno(f - .06), rolido=ra, tuerce=rf - ra)
    cojo = v * renguea * 7.5 * cos(f - .06)                                      # levanta la cabeza cuando apoya la mano que le duele
    q.update(cuello=(-7. + v * 2.6 * cos(2 * (f - .10)) + .5 * cojo, v * 3. * seno(f + .10)), cabeza=(-6. + v * 6.5 * cos(2 * (f - .19)) + cojo, v * 4.5 * seno(f + .02), v * 3.5 * seno(f + .22)),
             quijada=Q['masca'][0] + v * Q['masca'][1] * cos(2 * (f - .33)), oreja=v * 11. * cos(2 * (f - .30)), cola=(v * 10. * seno(f - .15), v * 5. * cos(2 * (f - .4))))
    return q


def poses(fase, renguea, error=None):
    """Una pose por cuadro: {hueso: cuánto se movió respecto del reposo (4x4)}."""
    R = []
    for n in range(ANDA + FRENA + QUIETO + 1):
        if n <= ANDA:
            f, v, t = (n / ANDA + fase) % 1., 1., 0.
        else:
            f, v, t = fase % 1., 1. - s3((n - ANDA) / FRENA), max(0., (n - ANDA - FRENA) / QUIETO)
        q = cuerpo(f, v, renguea)
        if n > ANDA:                                                    # parado: hunde la cabeza, respira y la mueve despacio; termina donde empezó
            k, e = 1. - v, 1 - cos(t)
            q['cabeza'] = (q['cabeza'][0] - 9. * k + 5. * e, q['cabeza'][1] + 4.5 * seno(t), q['cabeza'][2] + 2. * seno(t))
            q['cuello'] = (q['cuello'][0] - 4. * k + 1.6 * e, q['cuello'][1] + 3. * seno(t))
            q['z'] += .0035 * seno(2 * t)
            q['cabeceo'] += .35 * seno(2 * t)
            q['quijada'] += 1.4 * seno(2 * t)
            q['cola'] = (q['cola'][0] + 9. * seno(t) * abs(seno(t)), 0.)
            q['oreja'] += 26. * math.exp(-((t - .33) / .025) ** 2) + 18. * math.exp(-((t - .40) / .022) ** 2)
        G = lambda c, a, eje: Matrix.Translation(c) @ Matrix.Rotation(math.radians(a), 4, eje) @ Matrix.Translation(-c)
        H = HUESOS
        D = {}
        c = H['cuerpo'][1]
        D['cuerpo'] = Matrix.Translation((0, q['y'], q['z'])) @ G(c, q['giro'], 'Z') @ G(c, -q['cabeceo'], 'Y') @ G(c, q['rolido'], 'X')
        for m in ('lomo', 'pecho'):
            c = H[m][1]
            D[m] = D[H[m][0]] @ G(c, -q['giro'] * .5, 'Z') @ G(c, q['tuerce'] * .5, 'X')
        for m in ('cuello1', 'cuello2'):
            c = H[m][1]
            D[m] = D[H[m][0]] @ G(c, q['cuello'][1] * .5, 'Z') @ G(c, -q['cuello'][0] * .5, 'Y')
        c = H['cabeza'][1]
        D['cabeza'] = D['cuello2'] @ G(c, q['cabeza'][1], 'Z') @ G(c, -q['cabeza'][0], 'Y') @ G(c, q['cabeza'][2], 'X')
        D['quijada'] = D['cabeza'] @ G(H['quijada'][1], q['quijada'], 'Y')
        for l, k in (('i', 1), ('d', -1)):
            D['oreja_' + l] = D['cabeza'] @ G(H['oreja_' + l][1], k * q['oreja'], 'X')
        for i in range(4):                                              # la cola llega tarde, y más tarde cuanto más abajo
            c = H['cola%d' % i][1]
            D['cola%d' % i] = D[H['cola%d' % i][0]] @ G(c, (.5 + .3 * i) * q['cola'][0], 'X') @ G(c, (.4 + .3 * i) * q['cola'][1], 'Y')
        for i in range(4):
            x, alto, talon, dobla = pisada(i, f, 1. - (.35 * renguea if i == 1 else 0.))
            if n > ANDA:                                                # la que venía en el aire baja; las demás se quedan clavadas
                alto, talon, dobla = alto * v ** 2, talon * v, dobla * v
            S, N, y = Q['patas'][i], ADE_H if i < 2 else ATR_H, Q['y'][i]
            P = D[H[N[0] + str(i)][0]]
            # La pisada se busca en el piso de verdad y se lleva al cuerpo: aunque él suba, gire o se incline, la pezuña no se mueve.
            pie = P.inverted() @ Vector((Q['pisa'][i // 2] + x, y * Q['junta'], alto - Q['suelo'][i]))
            J = pata(i, pie.x - S[-1][0], 0., talon, dobla, -pie.z, error)
            a = Vector((S[0][0], y, S[0][1]))
            abre = math.degrees(math.atan2(pie.y - y, a.z - pie.z))
            P = P @ G(a, abre, 'X')
            for j, m in enumerate(N):
                p, r = J[j], J[j + 1]
                g = math.atan2(r[1] - p[1], r[0] - p[0]) - math.atan2(S[j + 1][1] - S[j][1], S[j + 1][0] - S[j][0])
                D[m + str(i)] = P @ Matrix.Translation((p[0], y, p[1])) @ Matrix.Rotation(-g, 4, 'Y') @ Matrix.Translation((-S[j][0], -y, -S[j][1]))
        R.append(D)
    return R


HUESOS = huesos()


def armar(nombre, partes, fase=0., renguea=0., zona='Carreta', **props):
    """partes: [(objeto, peso)]. Devuelve el esqueleto (con la malla colgada) en el origen; se ubica moviendo el esqueleto."""
    import formas as F
    solo = any(f == 'solo' for _, f in partes)
    for o, f in partes:
        if f != 'solo':
            pesar(o, f)
    m = F.unir(nombre, [o for o, _ in partes], (0, 0, 0))
    d = bpy.data.armatures.new(nombre + ' huesos')
    e = F.poner(bpy.data.objects.new(nombre + ' huesos', d), zona, animado=[ANDA, FRENA, QUIETO, ZANCADA], **props)
    vl = bpy.context.view_layer
    vl.update()
    for o in vl.objects:
        o.select_set(False)
    vl.objects.active = e
    e.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n, (padre, a, b) in HUESOS.items():
        h = d.edit_bones.new(n)
        h.head, h.tail, h.use_connect = a, b, False
        h.align_roll(Vector((0, 1, 0)))
        if padre:
            h.parent = d.edit_bones[padre]
    bpy.ops.object.mode_set(mode='OBJECT')
    if solo:
        pesar_solo(m, e)
    else:
        m.parent = e
        m.modifiers.new('Huesos', 'ARMATURE').object = e
    m['de_esqueleto'] = True
    e.animation_data_create()
    e.animation_data.action = bpy.data.actions.new(nombre + ' andar')
    err, REP = [], {b.name: b.matrix_local.copy() for b in d.bones}
    for n, D in enumerate(poses(fase, renguea, err)):
        for b in e.pose.bones:
            r, p = REP[b.name], HUESOS[b.name][0]
            q = ((D[p] @ r) if p else r).inverted() @ D[b.name] @ r
            b.rotation_mode = 'QUATERNION'
            b.location, g = q.to_translation(), q.to_quaternion()
            if n and b.rotation_quaternion.dot(g) < 0:
                g.negate()
            b.rotation_quaternion = g
            b.keyframe_insert('rotation_quaternion', frame=n)
            b.keyframe_insert('location', frame=n)
    print('  %s: %d vértices, %d huesos; a la pata más corta le faltaron %.1f mm' % (nombre, len(m.data.vertices), len(d.bones), max(err) * 1000))
    return e

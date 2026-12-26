"""Formas que no parecen hechas por computadora: troncos torcidos, tablas alabeadas, muros de adobe, paja, terreno, piedras, telas.
Lo que se siente «acartonado» casi siempre es la FORMA (planos perfectos, cantos vivos, piezas repetidas iguales), no la textura.
  import formas as F
  F.receta('Adobe', tipo='superficie', escaneo='Adobe', metros=2, duro=.02, blando=[.02, .8])
  F.muro('Pared sur', (0, 0), (6, 0), 2.6, .4, 'Adobe', 'Rancho', huecos=[(2.4, 0, 1.1, 2.05)])
Todas reciben el nombre del material y el de la zona (colección).
"""
import json
import math
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

R = np.random.default_rng(1)
U = R.uniform


def semilla(n):
    global R, U
    R = np.random.default_rng(n)
    U = R.uniform


def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def coleccion(n):
    c = bpy.data.collections.get(n)
    if not c:
        c = bpy.data.collections.new(n)
        bpy.context.scene.collection.children.link(c)
    return c


def receta(nombre, **kw):
    """Material con su receta para Unreal (los campos están en references/unreal.md). El color queda también en Blender, para ver algo ahí."""
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    from exportar import slug
    s = bpy.context.scene
    q = json.loads(s.get('recetas', '{}'))
    q[slug(nombre)] = kw
    s['recetas'] = json.dumps(q)
    c = kw.get('color') or kw.get('tinte')
    if c:
        m.diffuse_color = (*[v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c], 1)
    return m


def poner(ob, zona, **props):
    coleccion(zona).objects.link(ob)
    for k, v in props.items():
        ob[k] = v
    return ob


def malla(nombre, v, f, mat, zona, tonos=None, **props):
    """tonos: un número de 0 a 1 por cara, para que cada hebra o teja tenga el suyo."""
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(map(float, p)) for p in v], [], f)
    me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    if tonos is not None:
        a = me.color_attributes.new('Variacion', 'BYTE_COLOR', 'CORNER')
        t = np.repeat(np.asarray(tonos, 'f'), [len(p) for p in f])
        a.data.foreach_set('color', np.c_[t, t, np.full_like(t, .5), np.ones_like(t)].astype('f').ravel())
    me.update()
    return poner(bpy.data.objects.new(nombre, me), zona, **props)


def caja(nombre, a, b, mat, zona, **props):
    (x0, y0, z0), (x1, y1, z1) = a, b
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return malla(nombre, v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, zona, **props)


def _marco(d):
    d = Vector(d).normalized()
    a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized()
    return d, a, d.cross(a)


def tubo(nombre, puntos, radios, mat, zona, lados=10, irregular=.0, tapas=True, **props):
    """Tubo por una lista de puntos: ramas, cuerdas, cables, bejucos."""
    P, n = [Vector(p) for p in puntos], len(puntos)
    V, F, a = [], [], None
    fase = U(0, 50)
    for i, p in enumerate(P):
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        a = (a - d * a.dot(d)).normalized() if a and (a - d * a.dot(d)).length > .1 else _marco(d)[1]
        b = d.cross(a)
        for k in range(lados):
            g = 2 * math.pi * k / lados
            r = radios[i] * (1 + irregular * noise.noise(Vector((math.cos(g) * 1.3 + fase, math.sin(g) * 1.3, i * .45))))
            V.append(p + (a * math.cos(g) + b * math.sin(g)) * r)
    for i in range(n - 1):
        for k in range(lados):
            q = (k + 1) % lados
            F.append((i * lados + k, i * lados + q, (i + 1) * lados + q, (i + 1) * lados + k))
    if tapas:
        F += [tuple(range(lados))[::-1], tuple(range((n - 1) * lados, n * lados))]
    return malla(nombre, V, F, mat, zona, **props)


def tronco(nombre, a, b, r0, r1, mat, zona, torcido=.03, nudos=.18, **props):
    """Horcón, viga o poste de madera rolliza: se afina, se tuerce y tiene nudos."""
    a, b = Vector(a), Vector(b)
    d, u, w = _marco(b - a)
    n = max(5, int((b - a).length / .16))
    f = U(0, 100)
    P = [a.lerp(b, i / n) + (u * noise.noise(Vector((f, i / n * 2.2, 0))) + w * noise.noise(Vector((f, i / n * 2.2, 9)))) * torcido * 2 * math.sin(math.pi * i / n) for i in range(n + 1)]
    return tubo(nombre, P, [r0 + (r1 - r0) * i / n for i in range(n + 1)], mat, zona, 12, nudos, **props)


def tabla(nombre, a, b, ancho, grueso, mat, zona, arriba=(0, 0, 1), alabeo=.008, **props):
    """Tabla de a hasta b: algo combada y girada, con las puntas desparejas."""
    a, b = Vector(a) , Vector(b)
    d = (b - a).normalized()
    s = d.cross(Vector(arriba)).normalized()
    t, n, V, F = s.cross(d), max(3, int((b - a).length / .3)), [], []
    c, g, w = U(-1, 1) * alabeo, U(-1, 1) * alabeo * 1.6, ancho * U(.95, 1.03)
    a, b = a - d * U(0, .02), b + d * U(0, .025)
    for i in range(n + 1):
        k = i / n
        p = a.lerp(b, k) + t * (c * math.sin(math.pi * k) * 2) + s * U(-1, 1) * .0015
        e = t * g * (k - .5)
        V += [p - s * w / 2 - e, p + s * w / 2 + e, p + s * w / 2 + e - t * grueso, p - s * w / 2 - e - t * grueso]
    for i in range(n):
        q = i * 4
        F += [(q + m, q + (m + 1) % 4, q + 4 + (m + 1) % 4, q + 4 + m)[::-1] for m in range(4)]
    F += [(0, 1, 2, 3), (n * 4 + 3, n * 4 + 2, n * 4 + 1, n * 4)]
    return malla(nombre, V, F, mat, zona, **props)


def muro(nombre, p, q, alto, grueso, mat, zona, huecos=(), z=0., paso=.25, panza=.02, **props):
    """Muro grueso de adobe o taquezal entre p y q (x, y). huecos: (desde, abajo, ancho, alto) en metros, medidos desde p.
    La superficie ondula y se engorda abajo, como un repello hecho a mano."""
    p, q = Vector((*p, 0)), Vector((*q, 0))
    d = (q - p).normalized()
    n, L = Vector((-d.y, d.x, 0)), (q - p).length

    def cortes(fin, extra):
        c = sorted({0., fin, *[min(max(e, 0.), fin) for e in extra]})
        r = [0.]
        for a, b in zip(c, c[1:]):
            m = max(1, round((b - a) / paso))
            r += [a + (b - a) * i / m for i in range(1, m + 1)]
        return r
    X, Z = cortes(L, [v for h in huecos for v in (h[0], h[0] + h[2])]), cortes(alto, [v for h in huecos for v in (h[1], h[1] + h[3])])
    lleno = {(i, j) for i in range(len(X) - 1) for j in range(len(Z) - 1) if not any(h[0] < (X[i] + X[i + 1]) / 2 < h[0] + h[2] and h[1] < (Z[j] + Z[j + 1]) / 2 < h[1] + h[3] for h in huecos)}
    V, I, F = [], {}, []

    def v(i, j, lado):
        if (i, j, lado) not in I:
            b = p + d * X[i]
            o = panza * (noise.noise(Vector((b.x * .9, b.y * .9 + lado * 7, Z[j] * .9))) + .4 * noise.noise(Vector((b.x * 3, b.y * 3 + lado * 7, Z[j] * 3)))) + .035 * math.exp(-Z[j] * 2.2)
            I[i, j, lado] = len(V)
            V.append(b + n * ((grueso / 2 + o) * (1 if lado else -1)) + Vector((0, 0, z + Z[j])))
        return I[i, j, lado]
    for i, j in lleno:
        a, b, c, e = (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)
        F.append(tuple(v(*k, 0) for k in (a, b, c, e)))
        F.append(tuple(v(*k, 1) for k in (e, c, b, a)))
        for (di, dj), (s, t) in (((0, -1), (a, b)), ((1, 0), (b, c)), ((0, 1), (c, e)), ((-1, 0), (e, a))):
            if (i + di, j + dj) not in lleno:
                F.append((v(*t, 0), v(*s, 0), v(*s, 1), v(*t, 1)))
    return malla(nombre, V, F, mat, zona, **props)


def paja(nombre, borde, cumbre, mat, zona, paso=.15, hebra=.045, largo=.55, vuelo=.18, **props):
    """Faldón de techo de palma o paja: capas de hebras sobre una base cerrada. borde y cumbre: ((x,y,z), (x,y,z)) en el mismo sentido."""
    a0, a1, b0, b1 = (Vector(v) for v in (*borde, *cumbre))
    nor = (a1 - a0).cross(b0 - a0).normalized()
    nor = nor if nor.z > 0 else -nor
    V, F, T = [], [], []
    # La base no deja pasar la luz por las rendijas; por abajo se ve despareja.
    nx, ny = max(4, int((a1 - a0).length / .3)), max(4, int((b0 - a0).length / .3))
    for lado in (0, 1):
        for j in range(ny + 1):
            for i in range(nx + 1):
                p = a0.lerp(a1, i / nx).lerp(b0.lerp(b1, i / nx), j / ny)
                V.append(p + nor * ((.0 if lado else -.10) + .02 * noise.noise(p * 2.3 + Vector((0, 0, lado * 5)))))
    m = (nx + 1) * (ny + 1)
    for j in range(ny):
        for i in range(nx):
            q = j * (nx + 1) + i
            F += [(q, q + 1, q + nx + 2, q + nx + 1), (m + q + nx + 1, m + q + nx + 2, m + q + 1, m + q)]
    T += [.35] * len(F)
    baja = (a0 - b0).normalized()
    filas = int((b0 - a0).length / paso)
    for j in range(filas + 1):
        k = j / filas
        p0, p1 = a0.lerp(b0, k), a1.lerp(b1, k)
        lado = (p1 - p0).normalized()
        for i in range(int((p1 - p0).length / hebra) + 1):
            p = p0 + lado * (i * hebra + U(-.02, .02)) + nor * U(.0, .035)
            l, w = largo * U(.65, 1.25) * (1 if j else 1 + vuelo), hebra * U(.5, 1.1)
            dir = (baja + lado * U(-.16, .16) + nor * U(-.03, .07)).normalized()
            q, t = len(V), float(np.clip(R.normal(.5, .22), 0, 1))
            c = p + dir * l * .55 + nor * U(-.01, .02)
            e = p + dir * l - nor * U(.0, .05) - Vector((0, 0, U(0, .06) if j == 0 else 0))
            V += [p - lado * w / 2, p + lado * w / 2, c + lado * w / 2, c - lado * w / 2, e + lado * w * .15, e - lado * w * .15]
            F += [(q, q + 1, q + 2, q + 3), (q + 3, q + 2, q + 4, q + 5)]
            T += [t, t]
    return malla(nombre, V, F, mat, zona, T, **props)


def tejas(nombre, borde, cumbre, mat, zona, ancho=.20, largo=.38, **props):
    """Faldón de teja de barro: cada teja curva, algo corrida y con su tono."""
    a0, a1, b0, b1 = (Vector(v) for v in (*borde, *cumbre))
    sube, lado = (b0 - a0).normalized(), (a1 - a0).normalized()
    nor = lado.cross(sube) if lado.cross(sube).z > 0 else -lado.cross(sube)
    V, F, T = [], [], []
    for j in range(int((b0 - a0).length / (largo * .8)) + 1):
        for i in range(int((a1 - a0).length / ancho) + 1):
            for tapa in (0, 1):
                t, g = float(np.clip(R.normal(.5, .2), 0, 1)), U(-.03, .03)
                p = a0 + lado * ((i + .5 * tapa) * ancho + U(-.008, .008)) + sube * (j * largo * .8 + U(-.012, .012) + tapa * .03) + nor * (.05 * tapa + j * .002 + U(0, .008))
                q = len(V)
                for s, r in ((0, ancho * .56), (largo, ancho * .46)):
                    for k in range(6):
                        an = math.pi * k / 5
                        V.append(p + sube * s + lado * (math.cos(an) * r + g * s) + nor * (math.sin(an) * r * .62 * (1 if tapa else -1) + (.03 if s == 0 else 0)))
                F += [(q + k, q + k + 1, q + k + 7, q + k + 6) for k in range(5)]
                T += [t] * 5
    return malla(nombre, V, F, mat, zona, T, **props)


def terreno(nombre, altura, x0, x1, y0, y1, paso, mat, zona, **props):
    """altura(x, y) → z. mat puede ser una función (x, y, z, pendiente) → nombre, para que cambie de barro a pasto."""
    nx, ny = round((x1 - x0) / paso), round((y1 - y0) / paso)
    V = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    V = [(x, y, altura(x, y)) for x, y in V]
    F = [(q, q + 1, q + nx + 2, q + nx + 1) for j in range(ny) for i in range(nx) for q in [j * (nx + 1) + i]]
    if isinstance(mat, str):
        return malla(nombre, V, F, mat, zona, **props)
    ms, ks = [], []
    for f in F:
        p = [V[i] for i in f]
        c = [sum(v[i] for v in p) / 4 for i in range(3)]
        k = mat(*c, max(v[2] for v in p) - min(v[2] for v in p))
        if k not in ms:
            ms.append(k)
        ks.append(ms.index(k))
    o = malla(nombre, V, F, ms[0], zona, **props)
    for k in ms[1:]:
        o.data.materials.append(bpy.data.materials.get(k) or bpy.data.materials.new(k))
    o.data.polygons.foreach_set('material_index', ks)
    return o


def piedra(nombre, c, r, mat, zona, chata=.6, **props):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.)
    f, e = Vector((U(0, 90), U(0, 90), U(0, 90))), Vector((U(.8, 1.25), U(.8, 1.25), chata * U(.8, 1.2)))
    for v in bm.verts:
        q = v.co.normalized()
        k = 1 + .34 * noise.noise(q * 1.1 + f) + .13 * noise.noise(q * 2.9 + f) + .05 * noise.noise(q * 7 + f)
        v.co = Vector(c) + Vector((q.x * e.x, q.y * e.y, q.z * e.z)) * r * k
    V, F = [v.co.copy() for v in bm.verts], [tuple(v.index for v in g.verts) for g in bm.faces]
    bm.free()
    return malla(nombre, V, F, mat, zona, **props)


def mata(nombre, c, hojas, alto, mat, zona, ancho=.012, abre=.5, **props):
    """Mata de pasto o tule: hojas finas que se doblan con su peso. Para repetirla, usar .copy() del objeto con «modelo»."""
    V, F, T = [], [], []
    for _ in range(hojas):
        g, r, h, l = U(0, 2 * math.pi), U(0, .09), alto * U(.55, 1.15), abre * U(.3, 1.2)
        d, s, q, t = Vector((math.cos(g), math.sin(g), 0)), Vector((-math.sin(g), math.cos(g), 0)), len(V), float(np.clip(R.normal(.5, .2), 0, 1))
        for i in range(5):
            k = i / 4
            p = Vector(c) + d * (r + l * h * k * k) + Vector((0, 0, h * (k - .28 * l * k * k)))
            w = ancho * (1 - k * .92)
            V += [p - s * w, p + s * w]
        F += [(q + 2 * i, q + 2 * i + 1, q + 2 * i + 3, q + 2 * i + 2) for i in range(4)]
        T += [t] * 4
    return malla(nombre, V, F, mat, zona, T, **props)


def tela(nombre, borde, caida, mat, zona, pliegues=9, hondo=.05, **props):
    """Tela colgada con pliegues desparejos (cortina, hamaca vieja, manta). borde: (x,y,z) → (x,y,z); caida en metros."""
    a, b = Vector(borde[0]), Vector(borde[1])
    d = (b - a).normalized()
    n, L, f = Vector((-d.y, d.x, 0)), (b - a).length, U(0, 60)
    nx, nz = pliegues * 8, max(6, int(caida / .12))
    V = []
    for j in range(nz + 1):
        k = j / nz
        for i in range(nx + 1):
            t = i / nx + .012 * noise.noise(Vector((i * .08, k * 2, f)))
            o = hondo * (.35 + .65 * k) * (math.sin(2 * math.pi * (pliegues * t + .5 * noise.noise(Vector((t * 5, k * .8, f))))) + .5 * noise.noise(Vector((t * 7, k * 2, f + 5))))
            V.append(a + d * (t * L) + n * o - Vector((0, 0, k * caida + (.015 * noise.noise(Vector((t * 6, 0, f))) if j == nz else 0))))
    F = [(q, q + 1, q + nx + 2, q + nx + 1) for j in range(nz) for i in range(nx) for q in [j * (nx + 1) + i]]
    return malla(nombre, V, F, mat, zona, **props)


# ------------------------------------------------------------------ marcas para el juego
def vacio(nombre, pos, zona='Marcas', giro=0., **props):
    o = bpy.data.objects.new(nombre, None)
    o.location, o.rotation_euler = pos, (0, 0, math.radians(giro))
    return poner(o, zona, **props)


def volumen(nombre, x0, x1, y0, y1, z0, z1, zona='Marcas', **props):
    o = bpy.data.objects.new(nombre, None)
    o.empty_display_type, o.empty_display_size = 'CUBE', 1.
    o.location, o.scale = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2)
    return poner(o, zona, **props)


def camino(nombre, puntos, zona='Marcas', **props):
    """Por dónde anda algo: curva suave por los puntos. Ver CAMINO_ en exportar.py."""
    c = bpy.data.curves.new('CAMINO_' + nombre, 'CURVE')
    c.dimensions = '3D'
    s = c.splines.new('BEZIER')
    s.bezier_points.add(len(puntos) - 1)
    for b, p in zip(s.bezier_points, puntos):
        b.co, b.handle_left_type, b.handle_right_type = p, 'AUTO', 'AUTO'
    s.resolution_u = 10
    return poner(bpy.data.objects.new('CAMINO_' + nombre, c), zona, **props)


def unir(nombre, obs, origen, **props):
    """Varias piezas en una sola, con el origen donde se pida (el eje de una rueda, la cadera de una pata)."""
    vl, n = bpy.context.view_layer, sum(len(o.data.polygons) for o in obs)
    vl.update()                       # si no, lo recién creado en una colección nueva no se deja seleccionar y queda suelto
    for o in vl.objects:
        o.select_set(o in obs)
    vl.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    o = obs[0]
    if len(o.data.polygons) != n:
        raise RuntimeError('unir %s: quedaron piezas sueltas' % nombre)
    o.name = o.data.name = nombre
    m = o.matrix_world.copy()
    o.data.transform(Matrix.Translation(-Vector(origen)) @ m)
    o.matrix_world = Matrix.Translation(Vector(origen))
    for k, v in props.items():
        o[k] = v
    return o


def luz(nombre, pos, lumenes, temperatura=2700., tipo='POINT', mira=None, zona='Luces', cono=70., tam=(1., 1.), **props):
    l = bpy.data.lights.new(nombre, tipo)
    if tipo == 'SPOT':
        l.spot_size = math.radians(cono)
        l.spot_blend = .5
    elif tipo == 'AREA':
        l.shape, l.size, l.size_y = 'RECTANGLE', *tam
    o = bpy.data.objects.new(nombre, l)
    o.location = pos
    if mira:
        o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    return poner(o, zona, lumenes=float(lumenes), temperatura=float(temperatura), **props)


def camara(nombre, pos, mira, fov=75.):
    c = bpy.data.cameras.new(nombre)
    c.angle = math.radians(fov)
    o = bpy.data.objects.new(nombre, c)
    o.location, o.rotation_euler = pos, (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    return poner(o, 'Camaras')


def arbol(nombre, c, alto, copa, tronco_mat, hoja_mat, zona, hojas=2600, hoja=.13, **props):
    """Árbol ramificado con hojas de verdad (no tarjetas). Sirve de fondo y de noche; en primer plano, mejor uno escaneado."""
    V, F, T, I, puntas = [], [], [], [], []

    def rama(p, d, l, r, nivel):
        n, q, P = 5, p.copy(), [p.copy()]
        for i in range(n):
            d = (d + Vector((U(-1, 1), U(-1, 1), U(-.5, .7))) * (.13 + .05 * nivel)).normalized()
            q = q + d * l / n
            P.append(q.copy())
        lados, b = max(4, 9 - 2 * nivel), len(V)
        for i, x in enumerate(P):
            e, u, w = _marco(P[min(i + 1, n)] - P[max(i - 1, 0)])
            for k in range(lados):
                g = 2 * math.pi * k / lados
                V.append(x + (u * math.cos(g) + w * math.sin(g)) * r * (1 - .5 * i / n) * (1 + .15 * noise.noise(x * 3 + Vector((k, 0, 0))) + (.7 * math.exp(-i * 1.6) if nivel == 0 else 0)))
        for i in range(n):
            for k in range(lados):
                a = (k + 1) % lados
                F.append((b + i * lados + k, b + i * lados + a, b + (i + 1) * lados + a, b + (i + 1) * lados + k))
                T.append(.5)
                I.append(0)
        if nivel >= 2:
            puntas.extend(P[2:])
        if nivel < 3:
            for k in range(3 if nivel else 5):
                g = U(0, 2 * math.pi)
                e, u, w = _marco(d)
                rama(P[-1] if k < 2 else P[-2], (d * U(.35, .9) + (u * math.cos(g) + w * math.sin(g)) * copa * U(.6, 1.1)).normalized(), l * U(.55, .8), r * .5 * U(.75, 1.1), nivel + 1)
    rama(Vector(c), Vector((U(-.1, .1), U(-.1, .1), 1)), alto * .42, alto * .035, 0)
    for _ in range(hojas):
        p = puntas[R.integers(len(puntas))] + Vector((R.normal(0, .28), R.normal(0, .28), R.normal(0, .2)))
        d = Vector((U(-1, 1), U(-1, 1), U(-1, .3))).normalized()
        e, u, w = _marco(d)
        s, q = hoja * U(.6, 1.3), len(V)
        V.extend([p, p + d * s * .5 + u * s * .24, p + d * s, p + d * s * .5 - u * s * .24])
        F.append((q, q + 1, q + 2, q + 3))
        T.append(float(np.clip(R.normal(.5, .2), 0, 1)))
        I.append(1)
    o = malla(nombre, V, F, tronco_mat, zona, T, **props)
    o.data.materials.append(bpy.data.materials.get(hoja_mat) or bpy.data.materials.new(hoja_mat))
    o.data.polygons.foreach_set('material_index', I)
    return o


def repetir(ob, zona, lugares):
    """Copias que comparten la malla (en Unreal, una sola en memoria). lugares: (x, y, z, giro en grados, escala)."""
    for x, y, z, g, e in lugares:
        o = ob.copy()
        o.location, o.rotation_euler, o.scale = (x, y, z), (0, 0, math.radians(g)), (e, e, e * U(.92, 1.1))
        coleccion(zona).objects.link(o)


# ------------------------------------------------------------------ ruinas y figuras
def columna(nombre, x, y, z0, z1, ancho, mat, zona, capitel=True, gasta=.03, **props):
    """Pilar de mampostería gastado: base, fuste y capitel, con cantos comidos y sin una sola cara plana."""
    a, V, F = ancho / 2, [], []
    N = [(0, 1.38), (.22, 1.38), (.24, 1.22), (.38, 1.2), (.40, 1.)] if capitel else [(0, 1.)]
    A = [(.36, 1.), (.34, 1.12), (.22, 1.14), (.20, 1.32), (0, 1.34)] if capitel else [(0, 1.)]
    P = [(z0 + d, k) for d, k in N]
    n = max(4, int((z1 - z0 - .8) / .12))
    P += [(P[-1][0] + (z1 - A[0][0] - P[-1][0]) * i / n, 1.) for i in range(1, n)] + [(z1 - d, k) for d, k in A]
    m = 7
    for z, k in P:
        for l in range(4):
            for i in range(m):
                t = -1 + 2 * i / m
                u, v = ((t, -1), (1, t), (-t, 1), (-1, -t))[l]
                p = Vector((x + u * a * k, y + v * a * k, z))
                esq = max(0., abs(t) - .55) / .45
                q = gasta * (noise.noise(p * 2.1) + .6 * noise.noise(p * 6.3) - .9 * esq * max(0., noise.noise(p * 1.7 + Vector((9, 0, 0))) + .35) - .5 * esq)
                V.append(p + Vector((u, v, 0)).normalized() * q)
    c = 4 * m
    F = [(j * c + i, j * c + (i + 1) % c, (j + 1) * c + (i + 1) % c, (j + 1) * c + i) for j in range(len(P) - 1) for i in range(c)]
    F += [tuple(range(c))[::-1], tuple(range((len(P) - 1) * c, len(P) * c))]
    return malla(nombre, V, F, mat, zona, **props)


def cascote(nombre, r, mat, zona, **props):
    """Pedazo de pared caída: chato y de cantos quebrados."""
    bm = bmesh.new()
    k = int(U(5, 8))
    b = [bm.verts.new((math.cos(g) * r * U(.6, 1.15), math.sin(g) * r * U(.5, 1.), 0)) for g in sorted(U(0, 2 * math.pi) for _ in range(k))]
    h = r * U(.16, .5)
    t = [bm.verts.new((v.co.x * U(.78, 1.), v.co.y * U(.78, 1.), h * U(.8, 1.2))) for v in b]
    bm.faces.new(b[::-1])
    bm.faces.new(t)
    for i in range(k):
        bm.faces.new((b[i], b[(i + 1) % k], t[(i + 1) % k], t[i]))
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for v in bm.verts:
        v.co += Vector(noise.noise_vector(v.co * 3 / r)) * r * .07
    bm.verts.index_update()
    V, F = [v.co.copy() for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return malla(nombre, V, F, mat, zona, **props)


def silla(nombre, x, y, z, giro, mat, zona, caida=0., **props):
    """Silla de madera vieja; caida: grados que está volcada hacia atrás."""
    P, n0 = [], set(coleccion(zona).objects)
    for i in (-.19, .19):
        tronco('s', (i, -.18, 0), (i * 1.02, -.18, .44), .021, .023, mat, zona, .004, .08)
        tronco('s', (i, .19, 0), (i * 1.04, .25, .96), .022, .019, mat, zona, .008, .08)
        tabla('s', (i, -.18, .20), (i, .20, .20), .03, .018, mat, zona)
    for j in range(4):
        tabla('s', (-.22, -.16 + j * .115, .455), (.22, -.16 + j * .115, .455), .108, .016, mat, zona)
    for h in (.62, .74, .87):
        tabla('s', (-.19, .222 + (h - .6) * .1, h), (.19, .222 + (h - .6) * .1, h), .065, .014, mat, zona, arriba=(0, -1, 0))
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, 'Z') @ Matrix.Rotation(math.radians(-caida), 4, 'X')
    for o in set(coleccion(zona).objects) - n0:
        o.data.transform(M)
        o.name = nombre
        for k, v in props.items():
            o[k] = v


def suave(puntos, n):
    """n puntos sobre una curva que pasa por todos los dados."""
    P = [Vector(p) for p in puntos]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    L = []
    for i in range(n):
        t = i / (n - 1) * (len(P) - 3)
        k = min(int(t), len(P) - 4)
        a, b, c, d = P[k:k + 4]
        t -= k
        L.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return L


def velo(nombre, mat, vacio, zona, choques, frente=.19, largo=(1.02, 1.30), alto=.258, valle=.05, cuadros=46, **props):
    """Manto echado sobre la cabeza, con la cara hacia +X y el origen en el cuello: gira y cae desde ahí. Es una simulación de tela
    («alto»: dónde se apoya en la coronilla; «valle»: cuánto suben los bultos de los costados)
    sobre «choques» (cabeza, cuernos, hombros): se adivina que abajo hay algo, sin que se sepa qué. Adentro, una cara de nada («vacio», un negro mate)."""
    sc, nx, ny = bpy.data.scenes.new('tela'), 50, 64                    # poca malla para caer, y se afina después: con el doble tarda minutos
    f = U(0, 40)
    V = [(frente - largo[0] * i / (nx - 1) + .02 * noise.noise(Vector((k * .13, 3, f))) * (i < 3), (k / (ny - 1) - .5) * largo[1], alto + valle * min(1., (abs(k / (ny - 1) - .5) * largo[1] / .11) ** 2) + .012 * noise.noise(Vector((i * .17, k * .17, f)))) for i in range(nx) for k in range(ny)]
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(V, [], [(i * ny + k, i * ny + k + 1, (i + 1) * ny + k + 1, (i + 1) * ny + k) for i in range(nx - 1) for k in range(ny - 1)])
    o = bpy.data.objects.new(nombre, me)
    sc.collection.objects.link(o)
    g = o.vertex_groups.new(name='fijo')                                # la coronilla: si no, el peso de atrás se la lleva
    g.add([n for n, v in enumerate(V) if abs(v[1]) < .035 and -.03 < v[0] < .07], 1., 'REPLACE')
    T = []
    for q in choques:
        x = bpy.data.objects.new('choque', q.data.copy())
        x.matrix_world = q.matrix_world
        sc.collection.objects.link(x)
        x.modifiers.new('Choque', 'COLLISION')
        x.collision.thickness_outer = .010
        x.collision.cloth_friction = 12.
        T.append(x)
    m = o.modifiers.new('Tela', 'CLOTH')
    s, c = m.settings, m.collision_settings
    s.quality, s.mass, s.vertex_group_mass = 5, .28, 'fijo'
    s.tension_stiffness = s.compression_stiffness = 18.
    s.shear_stiffness, s.bending_stiffness, s.air_damping = 6., .35, 2.5
    c.collision_quality, c.distance_min = 2, .008
    m.point_cache.frame_start, m.point_cache.frame_end = 1, cuadros
    sc.frame_start, sc.frame_end = 1, cuadros
    for n in range(1, cuadros + 1):
        sc.frame_set(n)
    e = o.evaluated_get(sc.view_layers[0].depsgraph)
    P = [v.co.copy() for v in e.data.vertices]
    quieta = max((P[n] - Vector(V[n])).length for n in range(len(V)))
    if quieta < .05:
        print('  la tela no cayó:', nombre)
    for v, q in zip(me.vertices, P):
        v.co = q
    o.modifiers.clear()
    for x in T:
        bpy.data.objects.remove(x)
    sc.collection.objects.unlink(o)
    bpy.data.scenes.remove(sc)
    me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    poner(o, zona)
    m = o.modifiers.new('Fina', 'SUBSURF')
    m.levels = m.render_levels = 2
    m = o.modifiers.new('Grueso', 'SOLIDIFY')
    m.thickness, m.offset = .005, 0.
    W, E = [], 30
    for i in range(E + 1):
        a = math.radians(-70 + 150 * i / E)
        for k in range(31):
            b = math.radians(-80 + 160 * k / 30)
            W.append((.012 + .100 * math.cos(a) * math.cos(b), .096 * math.cos(a) * math.sin(b), .125 + .128 * math.sin(a)))
    v = malla(nombre + ' nada', W, [(i * 31 + k, i * 31 + k + 1, (i + 1) * 31 + k + 1, (i + 1) * 31 + k) for i in range(E) for k in range(30)], vacio, zona)
    return unir(nombre, [o, v], (0, 0, 0), **props)


def figura(nombre, x, y, z, alto, giro, mat, zona, cabeza=True, **props):
    """Silueta alta envuelta en un manto. Lo que da miedo es no distinguir nada: sin cara, sin detalles, y siempre a contraluz.
    Con la etiqueta «silueta» desaparece cuando el jugador se acerca."""
    # altura relativa, medio ancho, medio fondo, cuánto pliegue
    P = [(0, .30, .27, 1.), (.10, .27, .24, 1.), (.30, .235, .20, .8), (.50, .215, .175, .95), (.66, .205, .16, .85), (.76, .20, .145, .6), (.815, .165, .125, .35), (.845, .085, .09, .05),
         (.865, .052, .07, .02), (.895, .062, .083, .0), (.93, .070, .094, .0), (.965, .064, .086, .0), (.99, .038, .05, .0), (1., .004, .004, .0)]
    if not cabeza:                                                      # termina en el cuello: la cabeza y la capucha van aparte (ver capucha)
        P = P[:9] + [(.872, .004, .006, .0)]
    V, c, f = [], 72, U(0, 40)
    for i in range(len(P) - 1):
        n = max(3 if i > 3 else 1, int((P[i + 1][0] - P[i][0]) * alto / .05))
        for j in range(n + (i == len(P) - 2)):
            t = j / n
            q0, q1, q2, q3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]        # curva, no quiebres: hombros caídos y no de botella
            h, a, b, k = (.5 * (2 * q1[m] + (q2[m] - q0[m]) * t + (2 * q0[m] - 5 * q1[m] + 4 * q2[m] - q3[m]) * t ** 2 + (3 * q1[m] - q0[m] - 3 * q2[m] + q3[m]) * t ** 3) for m in range(4))
            a, b = max(a, .003), max(b, .003)
            for q in range(c):
                g = 2 * math.pi * q / c
                s = Vector((math.cos(g), math.sin(g), 0))
                r = 1 + k * (.085 * math.sin(g * 9 + 3.2 * noise.noise(Vector((s.x * 1.6, s.y * 1.6, h * 1.3 + f)))) + .045 * math.sin(g * 23 + 4 * noise.noise(Vector((s.x * 3, s.y * 3, h * 2 + f + 9)))) + .16 * noise.noise(Vector((math.cos(g) * 2, math.sin(g) * 2, h * 1.5 + f))))
                V.append((a * alto * .80 * math.cos(g) * r + .03 * math.sin(h * 3), b * alto * .70 * math.sin(g) * r - .03 * h * h, h * alto + (.012 * math.sin(g * 5) if h == 0 else 0)))
    n = len(V) // c
    F = [(j * c + q, j * c + (q + 1) % c, (j + 1) * c + (q + 1) % c, (j + 1) * c + q) for j in range(n - 1) for q in range(c)]
    M = Matrix.Rotation(math.radians(giro), 4, 'Z')
    o = malla(nombre, [M @ Vector(v) for v in V], F, mat, zona, **props)
    o.location = (x, y, z)
    return o

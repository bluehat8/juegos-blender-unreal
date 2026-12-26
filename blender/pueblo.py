"""Un pueblo colonial nicaragüense: casas de adobe con teja (enteras o en ruinas), tapias, cables, vela y la carreta con sus bueyes.
  import pueblo as P;  P.recetas();  P.casa('I1', (x0, y0), (x1, y1), 3.2, 'Cal vieja', [('v', 1.2), ('p', 4.)], 'Zocalo almagre', 'Puerta verde')
Las fachadas se escriben con la calle siempre a la derecha de p → q. Medidas en metros; el piso de la vereda está en z = VEREDA.
Todo sale con irregularidades: muros que ondulan, techos vencidos, tablas disparejas. Lo que se apoya en un muro tiene que sobresalir
6 cm o más, porque la ondulación se traga lo que asoma poco.
"""
import math
from pathlib import Path
import bpy
import numpy as np
import exportar
import formas as F
import cuadrupedo as C
from mathutils import Matrix, Vector, noise

U, R = F.U, F.R
CALAVERA, CALAVERA_GIRO = None, 0       # calavera humana (.glb o .fbx, se prepara como «Calavera») y cuánto girarla para que mire a +X; sin ella, bajo la capucha no hay nada
BUEY, BUEYES = None, ('BueyNegro', 'BueyOvero')      # un buey de una sola pieza (.fbx, con sus medidas en un .json al lado) y sus dos pelajes preparados; reemplaza al hecho acá
CABEZA, CABEZA_ESCALA = None, .46     # otra cabeza para la guía, entera (.fbx, mira a +X, con la base del cuello en el origen; textura preparada como «CabezaToro»), en lugar de la calavera
CRANEO = None                         # ruta de un cráneo de vaca .glb (con la escena se prepara como «Craneo»); sin él, la cabeza se modela con piel
Z0, G, VEREDA = -.10, .55, .17        # arranque de los muros, grueso, alto de la vereda (17 cm: se sube caminando)


def suave(a, b, x):
    t = min(1., max(0., (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def ruido(x, y, k, z=0.):
    return noise.noise(Vector((x * k, y * k, z)))


def hay(nombre):
    """¿Está preparado ese escaneo en Importar/Texturas?"""
    try:
        return any((exportar.Juego().dir_importar / 'Texturas').glob('T_%s_Color.*' % nombre))
    except (SystemExit, OSError):
        return False


def recetas():
    """Cal, adobe, teja, maderas y piedra. Con los escaneos Yeso, Piedra y Madera (recursos_y_licencias.md) el salto de realismo es grande; sin ellos usa color, manchas y grietas."""
    pared = dict(tipo='superficie', escaneo='Yeso', metros=1.7, contraste=1.4, relieve=2., rugosidad=.05, variacion=.05, macro=.45, descascarado=.30, debajo=(.30, .22, .15), mugre=.9, grietas=1.2, blando=[.012, 2.0], suave=60)
    for n, c in (('Cal vieja', (.47, .45, .39)), ('Cal ocre', (.45, .36, .23)), ('Cal celeste', (.32, .39, .40)), ('Cal rosada', (.45, .33, .29))):
        F.receta(n, **{**pared, 'color': c})
    F.receta('Adobe pelado', **{**pared, 'color': (.36, .27, .19), 'descascarado': .55})
    F.receta('Zocalo almagre', **{**pared, 'color': (.29, .15, .11), 'descascarado': .4})
    F.receta('Zocalo azul', **{**pared, 'color': (.16, .20, .25), 'descascarado': .4})
    F.receta('Teja', tipo='superficie', color=(.36, .21, .14), rugosidad=.9, variacion=.6, macro=.4, mugre=.6, suave=70)
    F.receta('Tablazon', tipo='superficie', escaneo='Madera', metros=1.4, color=(.15, .12, .09), variacion=.3, macro=.3, mugre=.5)
    F.receta('Viga', tipo='superficie', escaneo='Madera', metros=1.6, color=(.18, .15, .12), variacion=.3, macro=.3, mugre=.5, duro=.008, blando=[.010, 1.4])
    F.receta('Puerta verde', tipo='superficie', escaneo='Madera', metros=1.2, color=(.15, .21, .17), variacion=.35, macro=.3, mugre=.7, duro=.004)
    F.receta('Puerta parda', tipo='superficie', escaneo='Madera', metros=1.2, color=(.25, .19, .13), variacion=.35, macro=.3, mugre=.7, duro=.004)
    F.receta('Cantera', tipo='superficie', escaneo='Piedra', metros=1.2, color=(.34, .32, .28), variacion=.3, macro=.3, mugre=.7, duro=.015, blando=[.012, .5])
    F.receta('Vereda', tipo='superficie', escaneo='Piedra', metros=1.4, color=(.31, .26, .21), macro=.4, mugre=.8, suave=70)
    F.receta('Ramas', tipo='superficie', color=(.21, .18, .15), rugosidad=.9, macro=.3, mugre=.5, suave=60)
    F.receta('Cable', tipo='superficie', color=(.05, .05, .05), rugosidad=.7)
    F.receta('Palma bendita', tipo='superficie', color=(.50, .42, .25), rugosidad=.9, variacion=.4)
    F.receta('Cera', tipo='superficie', color=(.72, .66, .52), rugosidad=.5, suave=60)
    F.receta('Llama', tipo='emisivo', color=(1., .72, .36), nits=2600.)
    # Lo que viaja por un CAMINO_ lleva macro=0: esas manchas se calculan en el mundo y la pieza pasaría por debajo de ellas.
    cuero = dict(tipo='superficie', escaneo='Piel', metros=.42, contraste=1.6, relieve=2.8, rugosidad=-.05, variacion=.05, macro=0., mugre=.55, grietas=.5, suave=180)
    if hay('PelajeVaca'):                                               # Megascans «Cow Fur Tileable»: pelaje negro
        F.receta('Cuero negro', tipo='superficie', escaneo='PelajeVaca', metros=1., color=(.40, .36, .33), relieve=1.6, macro=0., mugre=.35, suave=180)
    else:
        F.receta('Cuero negro', **{**cuero, 'color': (.15, .13, .115), 'descascarado': .26, 'debajo': (.36, .26, .21)})      # donde perdió el pelo se ve la piel
    if hay('CueroOvero'):                                               # Megascans «Cow Skin Outside»: un cuero entero de 2 × 2 m, con su lomo y sus patas
        F.receta('Cuero overo', tipo='superficie', escaneo='CueroOvero', metros=1., relieve=1.5, macro=0., mugre=.35, suave=180)
    else:
        F.receta('Cuero overo', **{**cuero, 'color': (.60, .54, .44), 'descascarado': .42, 'debajo': (.12, .095, .08)})      # las manchas del overo
    for n, k, c in (('Buey negro', BUEYES[0], (.107, .095, .088)), ('Buey overo', BUEYES[1], (.25, .213, .178))):       # de noche, un pelaje con su color de día se ve blanco
        F.receta(n, tipo='superficie', escaneo=k, color=c, metros=1., relieve=1.5, macro=0., mugre=.2, suave=180)
    F.receta('Craneo', tipo='superficie', escaneo='Craneo', metros=1., relieve=1.3, macro=0., mugre=.25, suave=180)
    F.receta('Hueso', tipo='superficie', escaneo='Marfil', metros=.30, color=(.52, .47, .38), contraste=1.5, relieve=1.6, rugosidad=.15, macro=0., mugre=.6, grietas=.8, suave=180)
    F.receta('Cuerno', tipo='superficie', escaneo='Marfil', metros=.30, color=(.40, .35, .26), contraste=1.5, relieve=1.6, rugosidad=.1, macro=0., mugre=.8, grietas=.8, suave=80)
    F.receta('Casco', tipo='superficie', escaneo='Marfil', metros=.20, color=(.10, .085, .07), contraste=1.4, relieve=1.6, rugosidad=.15, macro=0., mugre=.6, grietas=.8, suave=60)
    F.receta('Ojo', tipo='superficie', color=(.03, .02, .016), rugosidad=.06, macro=0., macro_rugosidad=0., suave=180)
    F.receta('Tabla de carreta', tipo='superficie', escaneo='Madera', metros=1.4, color=(.15, .12, .09), variacion=.3, macro=0., mugre=.6, grietas=.5)
    F.receta('Palo de carreta', tipo='superficie', escaneo='Madera', metros=1.6, color=(.18, .15, .12), variacion=.3, macro=0., mugre=.6, grietas=.5)
    F.receta('Nada', tipo='superficie', color=(.004, .004, .004), rugosidad=1., suave=180)                       # el hueco de la capucha: no devuelve luz
    F.receta('Cabeza de toro', tipo='superficie', escaneo='CabezaToro', metros=1., relieve=1.6, macro=0., mugre=.2, suave=180)
    F.receta('Calavera', tipo='superficie', escaneo='Calavera', metros=1., color=(.43, .36, .26), contraste=1.5, relieve=1.4, rugosidad=.62, macro=0., mugre=.2, suave=180)
    F.receta('Cuerno viejo', tipo='superficie', escaneo='Marfil', metros=.22, color=(.20, .16, .12), contraste=1.7, relieve=2.6, rugosidad=.2, macro=0., mugre=.7, grietas=.8, suave=60)
    F.receta('Manto', tipo='tela', color=(.022, .021, .020), rugosidad=.95, pelusa=.12, suave=80)      # con pelusa, alumbrada de frente se vuelve gris
    F.receta('Llanta', tipo='superficie', color=(.12, .09, .07), rugosidad=.7, metalico=.6, macro=.4, mugre=.6, duro=.003)


class Frente:
    """Coordenadas de una fachada: a = metros desde p, s = hacia la calle (0 en el medio del muro), z."""

    def __init__(self, p, q):
        self.p, self.q = Vector((*p, 0)), Vector((*q, 0))
        self.L = (self.q - self.p).length
        self.d = (self.q - self.p).normalized()
        self.f = Vector((self.d.y, -self.d.x, 0))

    def __call__(self, a, s, z):
        return self.p + self.d * a + self.f * s + Vector((0, 0, z))

    def xy(self, a, s=0.):
        return self(a, s, 0)[:2]


def losa(nombre, a0, a1, b1, b0, grueso, mat, zona, **props):
    """Tablero inclinado con espesor, por cuatro esquinas en ronda."""
    n = (Vector(a1) - Vector(a0)).cross(Vector(b0) - Vector(a0)).normalized() * grueso
    n = n if n.z > 0 else -n
    v = [Vector(k) for k in (a0, a1, b1, b0)]
    return F.malla(nombre, v + [k - n for k in v], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], mat, zona, **props)


def culata(nombre, f, a, zr, fondo, mat, zona):
    """Pared del costado, que sube hasta el techo a dos aguas."""
    S, V, C = [G / 2 - .02 - (fondo + G / 2) * i / 14 for i in range(15)], [], []
    for i, s0 in enumerate(S):
        for j in range(9):
            for g in (0, .34):
                V.append(f(a + g + .03 * ruido(s0, j * .4, .9, a + g), s0, Z0 + (zr(s0) - Z0) * j / 8))
    k = lambda i, j, g: (i * 9 + j) * 2 + g
    for i in range(14):
        for j in range(8):
            C += [(k(i, j, 0), k(i + 1, j, 0), k(i + 1, j + 1, 0), k(i, j + 1, 0)), (k(i, j, 1), k(i, j + 1, 1), k(i + 1, j + 1, 1), k(i + 1, j, 1))]
    return F.malla(nombre, V, C, mat, zona)


def puerta(f, a, ancho, alto, mat, zona, cruz=True):
    for k in (-1, 1):                                                   # dos hojas de tablas, apenas desparejas
        for i in range(3):
            c = a + ancho / 2 + k * (i + .5) * ancho / 6
            F.tabla('Hoja', f(c, -.06 + U(-.006, .006), VEREDA + .03), f(c, -.06 + U(-.006, .006), VEREDA + alto), ancho / 6 * .97, .035, mat, zona, arriba=f.f)
        for h in (.35, 1.15, 1.95):
            F.tabla('Traba', f(a + ancho / 2 + k * .03, -.025, VEREDA + h), f(a + ancho / 2 + k * (ancho / 2 - .02), -.025, VEREDA + h), .12, .03, mat, zona, arriba=f.f)
    if cruz:
        c, z = a + ancho * .5 + U(-.05, .05), VEREDA + 1.62
        F.tabla('Cruz de palma', f(c, .012, z - .16), f(c + U(-.02, .02), .012, z + .15), .026, .008, 'Palma bendita', zona, arriba=f.f, sin_choque=True)
        F.tabla('Cruz de palma', f(c - .10, .018, z + .05 + U(-.015, .015)), f(c + .10, .018, z + .05), .024, .008, 'Palma bendita', zona, arriba=f.f, sin_choque=True)


def marco(f, a, ancho, z0, z1, zona):
    F.tabla('Dintel', f(a - .24, G / 2 + .065, z1 + .08), f(a + ancho + .24, G / 2 + .065, z1 + .08 + U(-.015, .015)), .19, .16, 'Viga', zona, arriba=f.f, alabeo=.012)
    for k in (a + .045, a + ancho - .045):
        F.tabla('Jamba', f(k, .09, z0), f(k, .09, z1), .09, .12, 'Viga', zona, arriba=f.f, alabeo=.006)


def ventana(f, a, ancho, zona, mat, abierta=False):
    z0, z1 = VEREDA + .95, VEREDA + 2.25
    marco(f, a, ancho, z0, z1, zona)
    F.tabla('Repisa', f(a - .10, .22, z0 + .015), f(a + ancho + .10, .22, z0 + .015), .34, .06, 'Viga', zona)
    n = 6
    for i in range(n):
        c = a + .12 + (ancho - .24) * i / (n - 1)
        F.tronco('Barrote', f(c, .15, z0), f(c + U(-.01, .01), .15, z1), .019, .017, 'Viga', zona, .006, .12)
    F.tabla('Travesaño', f(a + .06, .15, z0 + .66), f(a + ancho - .06, .15, z0 + .66), .05, .05, 'Viga', zona, arriba=f.f)
    if not abierta:
        for i in range(5):
            c = a + ancho * (i + .5) / 5
            F.tabla('Postigo', f(c, -.05, z0), f(c, -.05 + U(-.006, .006), z1), ancho / 5 * .97, .03, mat, zona, arriba=f.f)


def casa(n, p, q, alto, mat, huecos, zocalo=None, madera='Puerta parda', fondo=5.6, vuelo=.80, caida=.50, rota=False, sin_cruz=False):
    """huecos: ('p' puerta o 'v' ventana, metros desde p). La rota queda abierta, con medio techo caído, y se puede entrar."""
    f, zona = Frente(p, q), 'Casa ' + n
    H, W = [], dict(p=1.16, v=1.05)
    for t, a in huecos:
        H.append((a, VEREDA - Z0, W[t], 2.24) if t == 'p' else (a, VEREDA - Z0 + .95, W[t], 1.30))
    F.muro('Frente', f.xy(0), f.xy(f.L), alto - Z0, G, mat, zona, H, z=Z0, panza=.035)
    if zocalo:
        F.muro('Zócalo', f.xy(0), f.xy(f.L), .92 - Z0, G + .035, zocalo, zona, [h for h, (t, _) in zip(H, huecos) if t == 'p'], z=Z0, panza=.035)
    zt = alto + .04
    zr = lambda k: zt - caida * k if k > -fondo / 2 else zt + caida * (k + fondo)
    for a in (0., f.L - .34):
        culata('Culata', f, a, lambda k: zr(k) - .04, fondo, 'Adobe pelado' if rota else mat, zona)
    F.muro('Fondo', f.xy(f.L, -fondo), f.xy(0, -fondo), alto - Z0, .4, 'Adobe pelado', zona, z=Z0, paso=.5)
    e, c = G / 2 + vuelo, -fondo / 2
    fin = f.L * .52 if rota else f.L + .08
    n = 5 if rota else 1
    for i in range(n):                                                  # en la rota, cada franja se corta en otro lado
        k0, k1, b = e + (c - e) * i / n, e + (c - e) * (i + 1) / n, fin + (U(-.75, .75) if rota else 0)
        losa('Tablazón', f(-.08, k0, zr(k0)), f(b, k0, zr(k0)), f(b, k1, zr(k1)), f(-.08, k1, zr(k1)), .035, 'Tablazon', zona)
        b -= U(.2, .5) if rota else .12
        F.tejas('Tejas', (f(-.05, k0 + .05, zr(k0) + .075), f(b, k0 + .05, zr(k0) + .075)), (f(-.05, k1 + (.30 if rota else 0), zr(k1) + .085), f(b, k1 + (.30 if rota else 0), zr(k1) + .085)), 'Teja', zona)
    F.tubo('Caballete', [f(-.08 + (fin + .08) * i / 12, c, zr(c) + .10 + U(-.012, .012)) for i in range(13)], [.12] * 13, 'Teja', zona, 8, .12)
    if not rota:
        losa('Tablazón de atrás', f(-.08, c, zr(c)), f(f.L + .08, c, zr(c)), f(f.L + .08, -fondo - .4, zr(-fondo - .4)), f(-.08, -fondo - .4, zr(-fondo - .4)), .06, 'Teja', zona)
    m = max(3, round(f.L / .72))
    for i in range(m + 1):                                              # canes: las puntas asoman bajo el alero
        a = .12 + (f.L - .24) * i / m + U(-.05, .05)
        F.tronco('Can', f(a, c if rota else -.5, zr(c if rota else -.5) - .10), f(a + U(-.03, .03), e - .06, zr(e - .06) - .10), .052, .044, 'Viga', zona, .012, .10)
    F.tronco('Solera', f(-.02, G / 2 - .02, alto - .10), f(f.L + .02, G / 2 - .02, alto - .10), .085, .08, 'Viga', zona, .015, .08)
    for (t, a), h in zip(huecos, H):
        if t == 'v':
            ventana(f, a, h[2], zona, madera, rota)
        else:
            marco(f, a, h[2], VEREDA, VEREDA + 2.24, zona)
            F.tabla('Umbral', f(a - .05, 0, VEREDA + .012), f(a + h[2] + .05, 0, VEREDA + .012), G + .04, .20, 'Cantera', zona)
            if not rota:
                puerta(f, a, h[2], 2.20, madera, zona, not sin_cruz)
    for o in F.coleccion(zona).objects:                                 # el techo viejo se vence en el medio: ningún alero queda recto
        for v in o.data.vertices:
            a = (v.co - f.p).dot(f.d)
            v.co.z -= suave(2.35, alto, v.co.z) * (.13 * (alto / 3.3) * math.sin(math.pi * min(1., max(0., a / f.L))) + .07 * noise.noise(Vector((a * .45, alto * 9, 0))))
    return f


def tapia(n, p, q, alto, hueco=None):
    f, zona = Frente(p, q), 'Tapias'
    F.muro(n, f.xy(0), f.xy(f.L), alto - Z0, .42, 'Adobe pelado', zona, [hueco] if hueco else [], z=Z0, panza=.05)
    for k in (1, -1):
        F.tejas('Bardal', (f(0, k * .34, alto - .02), f(f.L, k * .34, alto - .02)), (f(0, 0, alto + .13), f(f.L, 0, alto + .13)), 'Teja', zona, largo=.42)
    return f


def cable(a, b, flecha):
    a, b = Vector(a), Vector(b)
    F.tubo('Cable', [a.lerp(b, i / 14) - Vector((0, 0, flecha * 4 * (i / 14) * (1 - i / 14))) for i in range(15)], [.009] * 15, 'Cable', 'Postes', 5, sin_choque=True)


def vela(q, lumenes=12):
    """Una vela de verdad da 12 lúmenes: con 40 o más parece un foco."""
    q = Vector(q)
    F.tubo('Vela', [q, q + Vector((.002, 0, .06)), q + Vector((.004, .001, .13))], [.024, .021, .019], 'Cera', 'Vela', 14, .10)
    F.tubo('Charco de cera', [q, q + Vector((0, 0, .012))], [.055, .035], 'Cera', 'Vela', 14, .5)
    t = q + Vector((.004, .001, .135))
    F.tubo('Llama', [t, t + Vector((.001, 0, .012)), t + Vector((.002, 0, .030)), t + Vector((0, 0, .052))], [.003, .008, .006, .001], 'Llama', 'Vela', 8, sin_choque=True)
    F.luz('Luz de la vela', t + Vector((0, 0, .04)), lumenes, 1900., ies='candil', etiquetas='llama', bulbo=1., radio=6., niebla=.6)


# ---------------------------------------------------------------- la carreta
def _anillos(nombre, A, mat, z, y=0., lados=22):
    """Cuerpo hecho de óvalos: A = [(x, z, medio ancho, medio alto), ...]. Los óvalos se inclinan siguiendo la línea."""
    n, V, C = len(A), [], []
    for i, (x, h, ry, rz) in enumerate(A):
        a, b = A[max(i - 1, 0)], A[min(i + 1, n - 1)]
        d = Vector((b[0] - a[0], 0, b[1] - a[1])).normalized()
        V += [(x - d.z * rz * math.sin(g), y + ry * math.cos(g), h + d.x * rz * math.sin(g)) for g in (2 * math.pi * k / lados for k in range(lados))]
    C = [(i * lados + k, i * lados + (k + 1) % lados, (i + 1) * lados + (k + 1) % lados, (i + 1) * lados + k) for i in range(n - 1) for k in range(lados)]
    return F.malla(nombre, V, C + [tuple(range(lados))[::-1], tuple(range((n - 1) * lados, n * lados))], mat, z)


def _piel(nombre, partes, mat, voxel=.009, alisa=5, hoyos=(), arruga=.0045):
    """Una sola piel tensa sobre los huesos: funde las partes, alisa las uniones, hunde los hoyos (centro, radio, hondo) y arruga."""
    o = F.unir(nombre, partes, (0, 0, 0))
    m = o.modifiers.new('Fundir', 'REMESH')
    m.mode, m.voxel_size = 'VOXEL', voxel
    m = o.modifiers.new('Alisar', 'SMOOTH')
    m.factor, m.iterations = .5, alisa
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.data = me
    me.materials.clear()
    me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    N = [v.normal.copy() for v in me.vertices]
    f = U(0, 90)
    for v, n in zip(me.vertices, N):
        p = v.co.copy()
        v.co += n * arruga * (noise.noise(p * 6 + Vector((f, 0, 0))) + .7 * noise.noise(Vector((p.x * 26, p.y * 14, p.z * 9 + f))))
        for c, r, h in hoyos:
            k = (p - Vector(c)).length / r
            if k < 2.2:                                                 # el borde sube apenas: así se lee la cuenca
                v.co += n * h * (.12 * math.exp(-((k - 1.4) / .4) ** 2) - math.exp(-k ** 4))
    me.update()
    return o


def _liviana(o, parte):
    o.modifiers.new('Aligerar', 'DECIMATE').ratio = parte
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.data = me
    return o


def _uv(o, f):
    """UV propia de una pieza: f(punto, lado) → (u, v). «lado» es el signo de Y de la cara entera, para que la costura quede en la panza y no estire nada."""
    me = o.data
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    d = me.uv_layers.new(name='UVMetros').data
    for p in me.polygons:
        p.use_smooth = True
        s = 1 if p.center.y >= 0 else -1
        for l in p.loop_indices:
            d[l].uv = f(me.vertices[me.loops[l].vertex_index].co, s)
    return o


def _bordes(nombre, centro=.485, margen=.035):
    """De un escaneo recortado (con Alfa): en cada fila, desde y hasta qué U hay material alrededor del centro."""
    f = next((exportar.Juego().dir_importar / 'Texturas').glob('T_%s_Alfa.*' % nombre), None)
    if not f:
        return [(.06, .94)] * 64
    im = bpy.data.images.load(str(f), check_existing=True)
    w, h = im.size
    x = np.empty(w * h * 4, 'f')
    im.pixels.foreach_get(x)
    x = x.reshape(h, w, 4)[:, :, 0] > .5
    m, B = int(centro * w), []
    for y in range(0, h, 8):
        i, d = np.flatnonzero(~x[y, :m]), np.flatnonzero(~x[y, m:])
        B.append(((i[-1] if len(i) else 0) / w + margen, (m + (d[0] if len(d) else w - m)) / w - margen))
    B = np.array(B)
    B = np.array([(B[max(0, i - 6):i + 7, 0].max(), B[max(0, i - 6):i + 7, 1].min()) for i in range(len(B))])      # el peor caso cerca: sin saltos entre filas
    return [(min(a, centro - .06), max(b, centro + .06)) for a, b in B]


def _metros(o):
    for p in o.data.polygons:
        p.use_smooth = True
    exportar.uv_en_metros(o.data)
    return o


def _calavera(nombre, m, z, L, q):
    """Cráneo escaneado con quijada. Devuelve cómo pasar de sus medidas a las del buey: X hacia el hocico, los dientes en z = 0."""
    T = Matrix.Rotation(math.radians(43), 4, 'Y')
    T = Matrix.Translation(Vector((1.045, 0, 1.345)) - T @ Vector((-.25, 0, .16))) @ T
    if 'CraneoVaca' not in bpy.data.meshes:
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(CRANEO))
        N = [o for o in bpy.data.objects if o not in antes]
        o = next(o for o in N if o.type == 'MESH')
        me = o.data.copy()
        me.name = 'CraneoVaca'
        me.transform(Matrix.Rotation(math.radians(90), 4, 'Z') @ o.matrix_world)       # el escaneo mira a -Y
        me.uv_layers[0].name = 'UVMetros'
        me.materials.clear()
        me.materials.append(bpy.data.materials.get('Craneo') or bpy.data.materials.new('Craneo'))
        for x in N:
            bpy.data.objects.remove(x)
    o = bpy.data.objects.new(nombre + ' craneo', bpy.data.meshes['CraneoVaca'])
    F.poner(o, z, **dict(q, modelo='CraneoVaca'))
    o.matrix_world = T
    L.append(o)
    J = [F.tubo('j', [T @ Vector(v) for v in ((-.165, k * .070, .075), (-.150, k * .072, .01), (-.115, k * .068, -.055), (-.04, k * .058, -.062), (.06, k * .042, -.050), (.15, k * .024, -.034), (.215, k * .016, -.018), (.245, k * .012, .002))],
                [.013, .036, .044, .036, .027, .019, .016, .008], 'Hueso', z, 16) for k in (-1, 1)]
    o, I = _piel('j', J, 'Hueso', .005, 2, arruga=.002), T.inverted()
    for v in o.data.vertices:                                           # la quijada es una placa: alta y delgada
        p = I @ v.co
        c = math.copysign(np.interp(p.x, (-.165, -.115, -.04, .06, .15, .215, .245), (.070, .068, .058, .042, .024, .016, .012)), p.y)
        p.y = c + (p.y - c) * .42
        v.co = T @ p
    return T, _metros(o)


def _oreja(k, mat, z):
    V = []
    for i in range(7):
        t = i / 6
        for j in range(5):
            s, a = (j - 2) / 2, .055 * math.sin(math.pi * min(1, t * .93 + .10)) ** .7
            V.append((1.06 - .05 * t + s * a, k * (.095 + .15 * t), 1.285 - .115 * t ** 1.5 - .022 * (1 - s * s) * math.sin(math.pi * t) + .006 * noise.noise(Vector((t * 5, s * 3, k)))))
    return F.malla('oreja', V, [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(6) for j in range(4)], mat, z)


def _traer(f, clave, mat):
    """La malla de un modelo descargado o generado, lista para usar: una sola copia, UV del juego y el material de acá."""
    if clave not in bpy.data.meshes:
        antes = set(bpy.data.objects)
        (bpy.ops.import_scene.gltf if str(f).endswith('.glb') else bpy.ops.import_scene.fbx)(filepath=str(f))
        N = [o for o in bpy.data.objects if o not in antes]
        bpy.context.view_layer.update()
        o = next(o for o in N if o.type == 'MESH')
        me = o.data.copy()
        me.name = clave
        me.transform(o.matrix_world)
        me.uv_layers[0].name = 'UVMetros'
        for p in me.polygons:
            p.use_smooth = True
        for o in N:
            bpy.data.objects.remove(o)
    me = bpy.data.meshes[clave].copy()
    me.materials.clear()
    me.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    return me


def buey_entero(nombre, fase, claro, renguea, **q):
    M = C.leer(Path(BUEY).with_suffix('.json'))
    me = _traer(BUEY, 'BueyEntero', 'Buey overo' if claro else 'Buey negro')
    me.transform(Matrix.Scale(M['escala'], 4))
    o = F.poner(bpy.data.objects.new(nombre + ' piel', me), 'Carreta')
    bpy.context.view_layer.update()
    C.usar(M)
    e = C.armar(nombre, [(o, 'solo')], fase, renguea, 'Carreta', **q)
    C.usar()
    return [e]


def buey(nombre, fase, claro=False, renguea=0., **q):
    """Buey en los huesos, parado en (0, 0) mirando a +X, con esqueleto y andar propios (ver cuadrupedo.py). fase: cuánto va adelantado al otro; renguea: 0 a 1.
    Es una sola piel sobre los huesos; pegar tubos sin fundirlos se ve de cartón apenas le da la luz."""
    if BUEY:
        return buey_entero(nombre, fase, claro, renguea, **q)
    m, z, L0 = 'Cuero overo' if claro else 'Cuero negro', 'Carreta', []
    entero, u0 = claro and hay('CueroOvero'), U(0, 1)
    manto = _bordes('CueroOvero') if entero else None
    T = [(-1.07, 1.19, .06, .09), (-.96, 1.20, .14, .14), (-.80, 1.19, .17, .16), (-.60, 1.17, .125, .155), (-.42, 1.13, .135, .175), (-.20, 1.12, .185, .215), (.05, 1.10, .205, .24),
         (.30, 1.11, .19, .245), (.50, 1.14, .145, .225), (.66, 1.17, .105, .185), (.80, 1.19, .082, .16), (.95, 1.21, .07, .13), (1.08, 1.24, .068, .10)]

    def corte(x):                                                       # centro, medio ancho y medio alto del tronco en x
        i = max(1, next((n for n, a in enumerate(T) if a[0] >= x), len(T) - 1))
        a, b = T[i - 1], T[i]
        k = (x - a[0]) / (b[0] - a[0])
        return [a[c] + (b[c] - a[c]) * k for c in (1, 2, 3)]
    P = [_anillos('b', T, m, z),
         *([_anillos('b', [(1.00, 1.25, .070, .105), (1.07, 1.275, .090, .110), (1.125, 1.27, .096, .100), (1.16, 1.25, .088, .085)], m, z)] if CRANEO else [_anillos('b', [(1.02, 1.315, .040, .050), (1.06, 1.30, .080, .088), (1.13, 1.245, .104, .098), (1.20, 1.17, .100, .088), (1.265, 1.085, .080, .070), (1.33, 1.00, .070, .060), (1.39, .925, .080, .062), (1.425, .88, .074, .052), (1.445, .855, .045, .030)], m, z),
         _anillos('b', [(1.10, 1.21, .080, .060), (1.13, 1.125, .080, .062), (1.17, 1.05, .062, .046), (1.235, .965, .044, .030), (1.30, .885, .042, .025), (1.345, .832, .044, .021), (1.365, .808, .028, .012)], m, z)]),
         _anillos('b', [(.42, .885, .018, .05), (.60, .905, .015, .095), (.78, .955, .013, .10), (.94, 1.025, .013, .08), (1.06, 1.11, .013, .05)], m, z)]      # la papada
    x = -.98
    while x < .92:                                                      # vértebras, más altas en la cruz
        c, ry, rz = corte(x)
        a = c + rz + .045 * math.exp(-((x - .42) / .17) ** 2)
        P.append(F.tubo('b', [(x + .012, 0, c + rz - .05), (x, 0, a), (x - .008, 0, a + .016 + U(-.003, .004))], [.020, .017, .010], m, z, 8))
        x += .072
    P.append(F.tubo('b', [(x, 0, corte(x)[0] + corte(x)[2] - .012 + .035 * math.exp(-((x - .42) / .17) ** 2)) for x in (-.95, -.7, -.45, -.2, .05, .3, .42, .55, .75, .95)], [.020] * 10, m, z, 10))
    for i in range(10):
        x0 = -.40 + i * .087
        for k in (-1, 1):
            L = []
            for a in (.25, .6, 1., 1.4, 1.8, 2.2, 2.55):                # bajan hacia atrás, pegadas a la piel
                x = x0 - .10 * (a - .25) / 2.3
                c, ry, rz = corte(x)
                L.append((x, k * (ry + .003) * math.sin(a), c + (rz + .003) * math.cos(a)))
            P.append(F.tubo('b', L, [.010, .013, .014, .014, .013, .011, .008], m, z, 8))
    for k in (-1, 1):
        P += [F.tubo('b', [(-.84, k * .03, 1.33), (-.70, k * .15, 1.325), (-.60, k * .185, 1.285), (-.575, k * .165, 1.245)], [.030, .032, .034, .012], m, z, 12),      # la punta del anca
              F.tubo('b', [(-.92, k * .08, 1.27), (-1.03, k * .092, 1.235), (-1.06, k * .09, 1.21)], [.03, .028, .012], m, z, 10),
              F.tubo('b', [(.36, k * .050, 1.40), (.43, k * .105, 1.27), (.50, k * .128, 1.14), (.55, k * .125, 1.03), (.53, k * .10, .95)], [.016, .026, .034, .050, .030], m, z, 12)]             # la paleta
    H = [((1.195, k * .106, 1.205), .034, .038) for k in (-1, 1)] + [((1.12, k * .112, 1.27), .038, .012) for k in (-1, 1)] + [((1.415, k * .056, .915), .015, .018) for k in (-1, 1)] + [((-.56, k * .15, 1.18), .11, .022) for k in (-1, 1)]
    P = [_piel('b', P, m, hoyos=H[-2:] if CRANEO else H)]

    def tronco(p, s):                                                   # distancia al espinazo por la piel, y largo del cuerpo
        c, ry, rz = corte(min(max(p.x, T[0][0]), T[-1][0]))
        g, r = abs(math.atan2(p.y, p.z - c)), math.hypot(p.y, p.z - c)
        a = g * (ry + rz) / 2 + max(0., r - ry * rz / max(1e-4, math.hypot(rz * math.sin(g), ry * math.cos(g))))       # lo que cuelga (la papada) también gasta cuero
        if not entero:
            return (u0 + s * a, p.x)
        v = min(.93, max(.20, .20 + (p.x + 1.12) * .32))
        lados = manto[int(v * (len(manto) - 1))]                        # hasta dónde hay cuero en esa fila
        L = abs((lados[0] if s > 0 else lados[1]) - .485)
        d = (a * .62) % (2 * L)
        return (.485 - s * (d if d < L else 2 * L - d), v)              # donde se acaba, vuelve sobre sí mismo: ni se estira ni se cuela el fondo de la foto

    def pata(p, s, x=0., y=0.):
        g = math.atan2(p.y - y, p.x - x)
        return (.175 + .035 * math.sin(g), .17 + .26 * p.z) if entero else (u0 + .05 * abs(g), p.z)
    _uv(P[0], tronco)
    TC = None
    if CRANEO:
        TC, j = _calavera(nombre, m, z, L0, dict(q, modelo=True))
        P.append(j)
    for k in (-1, 1):
        b = TC @ Vector((-.195, k * .045, .165)) if TC else Vector((1.08, k * .055, 1.335))
        P.append(_metros(F.tubo('b', [b + Vector((x, k * y, h)) for x, y, h in ((0, 0, 0), (-.005, .05, .025), (0, .10, .045), (.012, .155, .065), (.03, .205, .10), (.06, .24, .16), (.09, .255, .235), (.12, .262, .315), (.145, .255, .375), (.16, .243, .415))],
                                [.034, .036, .034, .032, .028, .024, .019, .013, .008, .003], 'Cuerno', z, 16, .10)))
        if not TC:
            P.append(_metros(_anillos('b', [(1.195 - .017 * c, 1.202, .017 * s, .017 * s) for c, s in ((1, .1), (.8, .6), (.3, .95), (-.3, .95), (-.8, .6), (-1, .1))], 'Ojo', z, k * .072, 12)))
        P.append(_uv(_oreja(k, m, z), (lambda p, s: (.17 + .1 * abs(p.y), .25 + .3 * (p.x - 1.))) if entero else (lambda p, s: (abs(p.y), p.x))))
    P += [_uv(F.tubo('b', [(-1.06, 0, 1.25), (-1.13, .01, 1.10), (-1.135, -.015, .80), (-1.15, .01, .58)], [.026, .018, .013, .011], m, z, 10, .1), lambda p, s: pata(p, s, -1.13)),
          _uv(F.tubo('b', [(-1.15, .01, .60), (-1.155, .015, .52), (-1.15, 0, .43), (-1.155, .005, .35)], [.012, .026, .020, .003], 'Cuero negro', z, 10, .5), lambda p, s: (abs(p.y), p.z))]
    bpy.context.view_layer.update()
    P[0] = _liviana(P[0], .42)
    PE = [(P[0], C.pesos_cuerpo)]
    for o in L0:
        o.data = o.data.copy()                                          # el cráneo se comparte entre los dos: cada uno necesita el suyo
        PE.append((o, 'cabeza'))
    for o in P[1:-2]:
        r = o.name.split('.')[0]
        PE.append((o, 'quijada' if r == 'j' else 'oreja_' + ('i' if sum(v.co.y for v in o.data.vertices) > 0 else 'd') if r == 'oreja' else 'cabeza'))
    PE += [(o, C.pesos_cola) for o in P[-2:]]
    ade = [(.52, 1.13, .02), (.53, 1.08, .055), (.50, .94, .066), (.455, .79, .050), (.49, .63, .037), (.50, .49, .043), (.498, .40, .026), (.50, .22, .024), (.505, .145, .033), (.535, .075, .029)]
    atr = [(-.84, 1.23, .03), (-.82, 1.15, .085), (-.77, .99, .090), (-.72, .85, .062), (-.79, .69, .041), (-.885, .555, .037), (-.875, .46, .027), (-.86, .24, .024), (-.855, .145, .033), (-.825, .075, .029)]
    for i, (S, x, k, d) in enumerate(((ade, .44, 1, 0.), (ade, .44, -1, .5), (atr, -.80, 1, .5), (atr, -.80, -1, 0.))):
        y = k * .135
        a = [F.tubo('p', [(u, y * (1. - .45 * max(0., w - .86) / .3), w) for u, w, r in S], [r for u, w, r in S], m, z, 14, .10)]
        if S is atr:                                                    # el corvejón y el tendón
            a.append(F.tubo('p', [(-.77, y, .80), (-.87, y, .66), (-.93, y, .575), (-.90, y, .50)], [.018, .013, .020, .015], m, z, 10))
        else:
            a.append(F.tubo('p', [(.47, y, .90), (.415, y, .80), (.45, y, .68)], [.02, .026, .015], m, z, 10))
        c = [_uv(_piel('p', a, m, .008, 3), lambda p, s: pata(p, s, x, y))]
        u = S[-1][0]
        for s in (-1, 1):                                               # pezuña partida
            c.append(_metros(_anillos('p', [(u - .004, .088, .019, .026), (u + .006, .05, .024, .036), (u + .016, .0, .027, .048)], 'Casco', z, y * .96 + s * .023, 14)))
        bpy.context.view_layer.update()
        PE += [(c[0], C.pesos_pata(i))] + [(o, 'casco%d' % i) for o in c[1:]]
    return [C.armar(nombre, PE, fase, renguea, z, **q)]


CUERNO = ((-.005, .052, .195), (-.022, .096, .250), (-.045, .150, .262), (-.060, .197, .222), (-.048, .218, .155), (-.010, .214, .092), (.034, .204, .072), (.072, .196, .092), (.090, .196, .138))


def cuerno_torcido(k, z='Carreta', puntos=CUERNO, grueso=.031, n=220, lados=26):
    """Cuerno de carnero: anillos apretados, una cresta que se va enroscando y la punta lisa. k: 1 o -1, de qué lado."""
    V = []
    P = F.suave([(x, k * y, h) for x, y, h in puntos], n)
    a, f = Vector((0, 0, 1)), U(0, 40)
    for i, p in enumerate(P):
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        a = (a - d * a.dot(d)).normalized()
        b, t = d.cross(a), i / (n - 1)
        r = grueso * (1 - t) ** .62 + .0025
        for q in range(lados):
            g = 2 * math.pi * q / lados
            s = g - k * t * 4.2                                         # la cresta da poco más de media vuelta hasta la punta
            w = Vector((math.cos(g), math.sin(g), 0))
            anillo = abs(math.sin(math.pi * (t * 21 + 2.2 * noise.noise(Vector((f, 0, t * 7))) + .8 * noise.noise(w * 1.4 + Vector((0, 0, t * 11 + f))) + .15 * math.sin(s)))) ** .7
            anillo = anillo * (.55 + .6 * abs(noise.noise(Vector((3, f, t * 13))))) + .55 * noise.noise(Vector((w.x * 5, w.y * 5, t * 34 + f)))      # crecen desparejos: parejos parecen una manguera
            V.append(p + (a * math.cos(g) + b * math.sin(g)) * r * (1 + .30 * math.exp(-(math.sin(s / 2) / .22) ** 2) + (.17 * anillo - .10) * (1 - t ** 3)))
    C = [(i * lados + q, i * lados + (q + 1) % lados, (i + 1) * lados + (q + 1) % lados, (i + 1) * lados + q) for i in range(n - 1) for q in range(lados)]
    return _metros(F.malla('cuerno', V, C + [tuple(range(lados))[::-1], tuple(range((n - 1) * lados, n * lados))], 'Cuerno viejo', z))


def cabeza_guia(cuernos=True, alto=.235, z='Carreta', **q):
    """Lo que hay bajo la capucha, con el origen en el cuello y mirando a +X. None si no hay una calavera preparada."""
    if CABEZA:
        me = _traer(CABEZA, 'CabezaEntera', 'Cabeza de toro')
        me.transform(Matrix.Translation((-.02, 0, -.05)) @ Matrix.Scale(CABEZA_ESCALA, 4))     # el cuello se hunde en el manto
        return F.unir('Guía cabeza', [F.poner(bpy.data.objects.new('cabeza', me), z)], (0, 0, 0), modelo=True, gesto='cabeza', **q)
    if not CALAVERA or not hay('Calavera'):
        return None
    antes, f = set(bpy.data.objects), str(CALAVERA)
    (bpy.ops.import_scene.gltf if f.endswith('.glb') else bpy.ops.import_scene.fbx)(filepath=f)
    N = [o for o in bpy.data.objects if o not in antes]
    bpy.context.view_layer.update()
    P = []
    for o in (o for o in N if o.type == 'MESH'):
        me = o.data.copy()
        me.transform(Matrix.Rotation(math.radians(CALAVERA_GIRO), 4, 'Z') @ o.matrix_world)
        me.uv_layers[0].name = 'UVMetros'
        me.materials.clear()
        me.materials.append(bpy.data.materials.get('Calavera') or bpy.data.materials.new('Calavera'))
        x = F.poner(bpy.data.objects.new('calavera', me), z)
        if len(me.polygons) > 90000:                                    # los modelos generados vienen con medio millón de caras: en 23 cm no se notan y pesan
            m = x.modifiers.new('Menos', 'DECIMATE')
            m.ratio = 80000 / len(me.polygons)
            bpy.context.view_layer.update()
            x.data = bpy.data.meshes.new_from_object(x.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            x.modifiers.clear()
        P.append(x)
    for o in N:
        bpy.data.objects.remove(o)
    X = np.array([v.co[:] for o in P for v in o.data.vertices])
    lo, hi = X.min(0), X.max(0)
    e = alto / (hi[2] - lo[2])
    T = Matrix.Translation((.012, 0, .005)) @ Matrix.Scale(e, 4) @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    for o in P:
        o.data.transform(T)
        for p in o.data.polygons:
            p.use_smooth = True
    if cuernos:
        P += [cuerno_torcido(k, z) for k in (-1, 1)]
    return F.unir('Guía cabeza', P, (0, 0, 0), modelo=True, gesto='cabeza', **q)


def guia(cuernos=True, z='Carreta', alto=1.70, cabezon=1.18, **q):
    """La que va parada en la carreta, mirando a +X: [cuerpo, manto de la cabeza, cabeza]. La cabeza falta si no hay una calavera preparada."""
    n = alto * .849
    c = F.unir('Guía', [F.figura('Guía', 0, 0, 0, alto, 90, 'Manto', z, cabeza=False)], (0, 0, 0), sin_choque=True, **q)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1, location=(.012, 0, .125))
    e = bpy.context.object
    e.scale = (.105, .082, .125)
    # Para chocar alcanza con bultos simples: con las mallas de verdad la tela tarda minutos.
    X = [e, F.tubo('hombros', [(0, 0, -.52), (0, 0, -.22), (0, 0, -.13), (0, 0, -.07), (0, 0, -.02)], [.27, .25, .21, .13, .075], 'Manto', z, 24)]
    for v in X[1].data.vertices:
        v.co.x *= .68
    tela = {}
    if CABEZA:                                                          # la tela cae sobre la cabeza de verdad, sin el hocico: se adivinan los cuernos y las orejas
        me = _traer(CABEZA, 'CabezaEntera', 'Manto')
        me.transform(Matrix.Translation((-.02, 0, -.05)) @ Matrix.Scale(CABEZA_ESCALA, 4))
        x = F.poner(bpy.data.objects.new('bulto', me), z)
        _liviana(x, 1600 / len(me.polygons))
        for v in x.data.vertices:
            v.co.x = min(v.co.x, .13)
        bpy.data.objects.remove(X[0])
        X, tela = [x, X[1]], dict(alto=.66 * CABEZA_ESCALA - .02, valle=.36 * CABEZA_ESCALA, frente=.17, largo=(1.10, 1.45))
    elif cuernos:
        X += [cuerno_torcido(k, z, n=16, lados=8) for k in (-1, 1)]
    bpy.context.view_layer.update()
    v = F.velo('Guía manto', 'Manto', 'Nada', z, X, gesto='capucha', **tela, **q)
    for o in X:
        bpy.data.objects.remove(o)
    L = [c, v] + [o for o in (cabeza_guia(cuernos, z=z, **q),) if o]
    for o in L[1:]:
        o.data.transform(Matrix.Scale(cabezon, 4))                      # apenas más grande que lo normal: molesta sin que se note
        o.location = (0, 0, n)
    return L


def cadena(p, eslabones, zona='Carreta', **q):
    """Cadena que cuelga de p: eslabones alternados, cada uno un anillo ovalado de fierro."""
    p, L = Vector(p), []
    for i in range(eslabones):
        c, a = p - Vector((0, 0, .030 + i * .047)), Vector((1, 0, 0)) if i % 2 else Vector((0, 1, 0))
        L.append(F.tubo('e', [c + a * (.015 * math.cos(g)) + Vector((0, 0, .030 * math.sin(g))) for g in (2 * math.pi * k / 12 for k in range(13))], [.0052] * 13, 'Llanta', zona, 7))
    return F.unir('Cadena', L, p, **q)


def carreta(p, rumbo, camino, con_guia=True, cuernos=True):
    """Carreta de ruedas macizas con dos bueyes. p: el punto del suelo bajo el eje; rumbo en grados desde +X. Todo recorre el CAMINO_ de ese nombre."""
    q, z = dict(recorre=camino), 'Carreta'
    M = 'Palo de carreta'
    ANCHO, XB, YB = (.40, 2.28, .60) if BUEY else (.33, 2.45, .52)      # los cuernos de uno no tocan los del otro, y la nuca queda bajo el yugo
    P = [F.tabla('c', (-1.05, y, .88), (1.10, y, .88 + U(-.01, .01)), .20, .04, 'Tabla de carreta', z, alabeo=.012) for y in (-.42, -.21, 0, .21, .42)]
    P += [F.tronco('c', (-1.15, y, .82), (1.25, y, .82), .05, .05, M, z, .01) for y in (-.40, .40)]
    P += [F.tronco('c', (1.05, 0, .84), (3.55, 0, 1.30), .06, .05, M, z, .02), F.tronco('c', (0, -.86, .62), (0, .86, .62), .055, .055, M, z, .0), F.tronco('c', (3.42, -.62 - ANCHO, 1.39), (3.42, .62 + ANCHO, 1.39), .07, .06, M, z, .02)]
    for y in (-.50, .50):                                               # estacas y barandas
        P += [F.tronco('c', (x, y, .84), (x + U(-.03, .03), y * 1.12, 1.62 + U(-.12, .08)), .026, .020, M, z, .02) for x in (-.95, -.45, .05, .55, 1.02)]
        P += [F.tabla('c', (-1.02, y * 1.06, h), (1.08, y * 1.06, h + U(-.02, .02)), .10, .025, 'Tabla de carreta', z, arriba=(0, 1, 0), alabeo=.012) for h in (1.12, 1.42)]
    bulto = F.tubo('c', [(-.98, .05, 1.0), (-.72, .02, 1.12), (-.25, -.04, 1.06), (.02, 0, 1.13), (.22, .03, 1.02)], [.10, .24, .22, .27, .08], 'Manto', z, 22, .35)      # un bulto tapado: no se dice qué es
    # Lo que va suelto llega tarde al golpe: es lo que hace creer que la carreta pesa. floja: ciclos por segundo y dónde se apoya (x, z). cuelga: ciclos y de dónde (x, y, z).
    L = [F.unir('Carreta caja', P, (0, 0, .62), **q), F.unir('Carreta bulto', [bulto], (-.45, 0, .92), floja=[1.7, -.45, .92], **q)]
    for x, y, n in ((-1.10, .34, 17), (-1.12, -.22, 15), (-.30, -.50, 11), (.62, .47, 9)):
        L.append(cadena((x, y, .80), n, z, cuelga=[.55 / math.sqrt(n * .047), x, y, .80], **q))
    for y in (-.68, .68):                                               # tres tablones y dos travesaños, como las de verdad: nunca del todo redondas
        w = [F.tubo('r', [(0, y - .045, .62), (0, y + .045, .62)], [.60, .60], 'Tabla de carreta', z, 30, .012), F.tubo('r', [(0, y - .035, .62), (0, y + .035, .62)], [.625, .625], 'Llanta', z, 30, .008), F.tubo('r', [(0, y - .13, .62), (0, y + .13, .62)], [.10, .09], M, z, 12, .05)]
        w += [F.tabla('r', (x, y + math.copysign(.06, y), .12), (x, y + math.copysign(.06, y), 1.12), .11, .035, M, z, arriba=(0, 1, 0)) for x in (-.24, .24)]
        L.append(F.unir('Carreta rueda', w, (0, y, .62), rueda=.62, **q))
    for y, f in ((-YB, 0.), (YB, .37)):
        for o in buey('Buey overo' if y > 0 else 'Buey negro', f, y > 0, 0. if y > 0 else 1., **q):
            o.location += Vector((XB, y, 0))
            L.append(o)
    if con_guia:
        # Tres piezas: el cuerpo, el manto de la cabeza (gira y cae) y lo que hay abajo, que solo se muestra en la revelación (ver CAMINO_, «revela»).
        for o in guia(cuernos, z, floja=[.62, .55, .90], **q):
            o.location += Vector((.55, 0, .90))
            L.append(o)
    a = math.radians(rumbo)
    T = Matrix.Translation(Vector(p)) @ Matrix.Rotation(a, 4, 'Z')
    for o in L:
        o['sin_choque'] = True
        bpy.context.view_layer.update()
        o.matrix_world = T @ o.matrix_world                             # con su giro: el cráneo viene inclinado
    return L

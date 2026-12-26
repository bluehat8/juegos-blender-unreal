"""Un pueblo colonial nicaragüense: casas de adobe con teja (enteras o en ruinas), tapias, cables, vela y la carreta con sus bueyes.
  import pueblo as P;  P.recetas();  P.casa('I1', (x0, y0), (x1, y1), 3.2, 'Cal vieja', [('v', 1.2), ('p', 4.)], 'Zocalo almagre', 'Puerta verde')
Las fachadas se escriben con la calle siempre a la derecha de p → q. Medidas en metros; el piso de la vereda está en z = VEREDA.
Todo sale con irregularidades: muros que ondulan, techos vencidos, tablas disparejas. Lo que se apoya en un muro tiene que sobresalir
6 cm o más, porque la ondulación se traga lo que asoma poco.
"""
import math
import bpy
import formas as F
from mathutils import Matrix, Vector, noise

U, R = F.U, F.R
Z0, G, VEREDA = -.10, .55, .17        # arranque de los muros, grueso, alto de la vereda (17 cm: se sube caminando)


def suave(a, b, x):
    t = min(1., max(0., (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def ruido(x, y, k, z=0.):
    return noise.noise(Vector((x * k, y * k, z)))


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
    F.receta('Hueso', tipo='superficie', color=(.40, .37, .30), rugosidad=.7, macro=.4, mugre=.8, grietas=1., suave=70)
    F.receta('Cuero seco', tipo='superficie', color=(.13, .11, .09), rugosidad=.75, macro=.5, mugre=.7, grietas=1.4, suave=70)
    F.receta('Manto', tipo='tela', color=(.05, .05, .05), rugosidad=.95, suave=80)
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
def buey(nombre, fase, claro=False, **q):
    """Buey en los huesos, parado en (0, 0) mirando a +X. Las patas van sueltas, con el origen en la articulación: se balancean al andar."""
    m, z = 'Hueso' if claro else 'Cuero seco', 'Carreta'
    P = [F.tubo('b', [(-1.02, 0, 1.16), (-.86, 0, 1.24), (-.55, 0, 1.17), (-.10, 0, 1.12), (.28, 0, 1.20), (.52, 0, 1.24), (.74, 0, 1.14)], [.09, .19, .15, .17, .23, .20, .13], m, z, 18, .10),
         F.tubo('b', [(-1.0, 0, 1.36), (-.55, 0, 1.33), (0, 0, 1.31), (.36, 0, 1.45), (.60, 0, 1.38)], [.035, .032, .03, .055, .04], m, z, 10, .25),
         F.tubo('b', [(.62, 0, 1.22), (.92, 0, 1.20), (1.12, 0, 1.13)], [.15, .11, .09], m, z, 14, .10),
         F.tubo('b', [(1.06, 0, 1.24), (1.20, 0, 1.17), (1.42, 0, .98), (1.52, 0, .90)], [.10, .115, .075, .06], m, z, 14, .08),
         F.tubo('b', [(-1.06, 0, 1.24), (-1.16, .02, 1.0), (-1.15, -.02, .66), (-1.17, .01, .50)], [.028, .02, .017, .03], m, z, 8, .1)]
    for i in range(8):                                                  # costillas: lo que se ve cuando la luz viene de atrás
        x, h = -.36 + i * .115, .20 + .045 * math.sin(math.pi * i / 7)
        for k in (-1, 1):
            P.append(F.tubo('b', [(x, k * h * math.sin(a), 1.13 + h * 1.12 * math.cos(a)) for a in (.35, .8, 1.3, 1.8, 2.3, 2.7)], [.013, .017, .018, .017, .014, .009], m, z, 6))
    for k in (-1, 1):
        P.append(F.tubo('b', [(1.10, k * .07, 1.33), (1.10, k * .22, 1.40), (1.14, k * .33, 1.54), (1.19, k * .34, 1.70)], [.034, .029, .02, .005], 'Hueso', z, 10, .06))
        P.append(F.tubo('b', [(1.07, k * .09, 1.26), (1.02, k * .20, 1.23), (1.0, k * .27, 1.17)], [.02, .04, .008], m, z, 8, .1))
        P.append(F.tubo('b', [(-.86, k * .02, 1.34), (-.84, k * .17, 1.31), (-.82, k * .22, 1.22)], [.05, .06, .05], m, z, 8, .15))
    L = [F.unir(nombre, P, (0, 0, 1.1), **q)]
    for i, (x, k, d) in enumerate(((.44, 1, 0.), (.44, -1, .5), (-.80, 1, .5), (-.80, -1, 0.))):
        y, atras = k * .15, x < 0
        a = [F.tubo('p', [(x, y, 1.08), (x + (-.02 if atras else .02), y * 1.05, .80), (x + (.05 if atras else -.01), y, .56), (x + (-.07 if atras else .0), y, .50), (x + (-.02 if atras else .01), y, .10), (x + .03, y, .0)],
                    [.10, .075, .045, .048, .028, .052], m, z, 10, .12)]
        L.append(F.unir('%s pata %d' % (nombre, i), a, (x, y, 1.02), paso=[15., (d + fase) % 1., 1.25], **q))
    return L


def carreta(p, rumbo, camino, con_guia=True):
    """Carreta de ruedas macizas con dos bueyes. p: el punto del suelo bajo el eje; rumbo en grados desde +X. Todo recorre el CAMINO_ de ese nombre."""
    q, z = dict(recorre=camino), 'Carreta'
    M = 'Viga'
    P = [F.tabla('c', (-1.05, y, .88), (1.10, y, .88 + U(-.01, .01)), .20, .04, 'Tablazon', z, alabeo=.012) for y in (-.42, -.21, 0, .21, .42)]
    P += [F.tronco('c', (-1.15, y, .82), (1.25, y, .82), .05, .05, M, z, .01) for y in (-.40, .40)]
    P += [F.tronco('c', (1.05, 0, .84), (3.55, 0, 1.30), .06, .05, M, z, .02), F.tronco('c', (0, -.86, .62), (0, .86, .62), .055, .055, M, z, .0), F.tronco('c', (3.42, -.95, 1.39), (3.42, .95, 1.39), .07, .06, M, z, .02)]
    for y in (-.50, .50):                                               # estacas y barandas
        P += [F.tronco('c', (x, y, .84), (x + U(-.03, .03), y * 1.12, 1.62 + U(-.12, .08)), .026, .020, M, z, .02) for x in (-.95, -.45, .05, .55, 1.02)]
        P += [F.tabla('c', (-1.02, y * 1.06, h), (1.08, y * 1.06, h + U(-.02, .02)), .10, .025, 'Tablazon', z, arriba=(0, 1, 0), alabeo=.012) for h in (1.12, 1.42)]
    P.append(F.tubo('c', [(-.98, .05, 1.0), (-.72, .02, 1.12), (-.25, -.04, 1.06), (.02, 0, 1.13), (.22, .03, 1.02)], [.10, .24, .22, .27, .08], 'Manto', z, 22, .35))      # un bulto tapado: no se dice qué es
    L = [F.unir('Carreta caja', P, (0, 0, .62), **q)]
    for y in (-.68, .68):                                               # tres tablones y dos travesaños, como las de verdad: nunca del todo redondas
        w = [F.tubo('r', [(0, y - .045, .62), (0, y + .045, .62)], [.60, .60], 'Tablazon', z, 30, .012), F.tubo('r', [(0, y - .035, .62), (0, y + .035, .62)], [.625, .625], 'Llanta', z, 30, .008), F.tubo('r', [(0, y - .13, .62), (0, y + .13, .62)], [.10, .09], M, z, 12, .05)]
        w += [F.tabla('r', (x, y + math.copysign(.06, y), .12), (x, y + math.copysign(.06, y), 1.12), .11, .035, M, z, arriba=(0, 1, 0)) for x in (-.24, .24)]
        L.append(F.unir('Carreta rueda', w, (0, y, .62), rueda=.62, **q))
    for y, f in ((-.52, 0.), (.52, .37)):
        for o in buey('Buey overo' if y > 0 else 'Buey negro', f, y > 0, **q):
            o.location += Vector((2.45, y, 0))
            L.append(o)
    if con_guia:
        o = F.figura('Guía', 0, 0, 0, 1.62, 0, 'Manto', z)
        L.append(F.unir('Guía', [o], (0, 0, 0), sin_choque=True, **q))
        L[-1].location = (.55, 0, .90)
    a = math.radians(rumbo)
    T = Matrix.Translation(Vector(p)) @ Matrix.Rotation(a, 4, 'Z')
    for o in L:
        o['sin_choque'] = True
        bpy.context.view_layer.update()
        o.matrix_world = T @ Matrix.Translation(o.location)
    return L

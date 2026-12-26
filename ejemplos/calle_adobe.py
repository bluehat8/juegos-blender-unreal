"""Tercer ejemplo: una cuadra de casas de adobe de noche y la Carretanagua que pasa. Usa el kit de pueblo.py y los eventos (CAMINO_, EVENTO_).
  blender -b --factory-startup -P calle_adobe.py            (desde la carpeta que tiene juego.json)
La calle va hacia +Y y dobla apenas a la izquierda. La única luz fría viene con la carreta, por la calle que cruza: ella no pasa las esquinas.
"""
import json
import math
import sys
from pathlib import Path
AQUI = Path(__file__).resolve().parent.parent
SKILL = AQUI if (AQUI / 'blender/formas.py').exists() else Path.home() / '.claude/skills/juegos-blender-unreal'      # anda en la skill y copiado al juego
sys.path.insert(0, str(SKILL / 'blender'))
sys.dont_write_bytecode = True
import bpy
import numpy as np
import formas as F
import pueblo as P
import exportar
from mathutils import Vector, noise

F.limpiar()
F.semilla(1991)
U, R, VEREDA, ruido, suave = F.U, F.R, P.VEREDA, P.ruido, P.suave
s = bpy.context.scene
s['clima'] = 'terror'
# La luna viene de adelante y de la derecha (dir es hacia dónde viaja la luz): aclara las fachadas de la izquierda y deja a las otras como recorte.
s['clima_cambios'] = json.dumps(dict(sol=dict(lux=.50, temp=7200., dir=(-.55, -.50, -.67), ancho=2.)))
P.CALAVERA = next(iter(sorted(f for f in (exportar.Juego().dir_importar / 'Escaneos').rglob('*calavera*') if f.suffix in ('.fbx', '.glb'))), None)       # lo que hay bajo el manto de la guía
_e = exportar.Juego().dir_importar / 'Escaneos'
P.BUEY, P.CABEZA = (next(iter(sorted(_e.rglob(n))), None) for n in ('buey_piel.fbx', 'cabeza_toro.fbx'))      # si están, reemplazan a los bueyes y a la calavera hechos acá
P.CRANEO = next(iter(sorted((exportar.Juego().dir_importar / 'Escaneos').rglob('*skull*.glb'))), None)      # con un cráneo escaneado, los bueyes lo llevan a la vista
P.recetas()
F.receta('Barro', tipo='superficie', escaneo='Piedra', metros=1.8, color=(.26, .21, .16), relieve=1.6, macro=.4, mugre=.6, mojado=.35, charcos=.06, suave=80)
F.receta('Cascote', tipo='superficie', escaneo='Yeso', metros=.9, color=(.38, .32, .25), variacion=.45, mugre=.7, suave=30)
F.receta('Agua quieta', tipo='superficie', color=(.05, .05, .045), rugosidad=.03, variacion=0., macro=0., macro_rugosidad=.02, suave=80)
F.receta('Zacate seco', tipo='hoja', color=(.38, .33, .20), rugosidad=.9, variacion=.6, traslucidez=.4, suave=80)
F.receta('Hoja seca', tipo='hoja', color=(.27, .20, .12), rugosidad=.8, variacion=.6, traslucidez=.4)


def eje(y):                           # por dónde va el medio de la calle
    return -.0036 * max(0., y - 8) ** 2


def altura(x, y):
    m = .72 + .75 * ruido(x, y, .8, 6.)
    huella = lambda u: m * (-.125 * math.exp(-((abs(u) - .72) / .13) ** 2) + .020 * math.exp(-((abs(u) - .72) / .36) ** 2))
    # Las huellas llegan a la esquina y se cortan; vuelven a empezar en la otra calle. Ella no dobla.
    z = huella(x - eje(y) + .10 * ruido(0, y, .35)) * suave(36., 32.5, y) + huella(y - 41.4 + .10 * ruido(x, 0, .35, 5.)) * suave(-8., -10.5, x)
    for px, py, r in ((.9, 17.5, 1.3), (-.5, 30.5, 1.7)):
        z -= .085 * math.exp(-(((x - eje(py) - px) / r) ** 2 + ((y - py) / (r * 1.5)) ** 2) ** 1.5)
    return z + .012 * abs(ruido(x, y, 3.6, 7.)) + .045 * ruido(x, y, .45) + .022 * ruido(x, y, 1.9, 4.) + .008 * ruido(x, y, 6., 2.)


# ---------------------------------------------------------------- suelo, veredas y charcos
o = F.terreno('Calle', lambda u, y: altura(eje(y) + u, y) - .006 * suave(37.8, 38., y), -3.8, 3.8, -5.0, 38.3, .07, 'Barro', 'Suelo')
for v in o.data.vertices:             # la malla dobla con la calle: si no, las huellas salen en serrucho
    v.co.x += eje(v.co.y)
F.terreno('Calle que cruza', altura, -21.6, 12.4, 38., 46., .1, 'Barro', 'Suelo')
F.malla('Charcos', [(eje(y) + u, y, -.072) for y in range(8, 35) for u in (-1.5, 1.5)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(26)], 'Agua quieta', 'Suelo', sin_choque=True)
for lado in (-1, 1):
    a, b = sorted((lado * 2.44, lado * 3.64))
    o = F.terreno('Vereda', lambda x, y: VEREDA + .018 * ruido(x, y, 1.1, lado) + .008 * ruido(x, y, 5.), a, b, -4.4, 38., .2, 'Vereda', 'Suelo')
    for v in o.data.vertices:
        v.co.x += eje(v.co.y)
    y = -4.4
    while y < 37.9:
        l = min(U(.45, .95), 38. - y)
        F.tabla('Cordón', (eje(y) + lado * 2.42 + U(-.02, .02), y + .01, VEREDA + U(.0, .03)), (eje(y + l) + lado * 2.42 + U(-.02, .02), y + l - .02, VEREDA + U(.0, .03)), .24, .36, 'Cantera', 'Suelo', alabeo=.012)
        y += l
    F.tabla('Cordón', (eje(38) + lado * 2.42, 38., VEREDA + .01), (eje(38) + lado * 3.75, 38., VEREDA + .01), .24, .36, 'Cantera', 'Suelo')
F.terreno('Vereda', lambda x, y: VEREDA + .018 * ruido(x, y, 1.1, 8.), -21.6, 12.4, 44.2, 45.4, .2, 'Vereda', 'Suelo')
x = -21.6
while x < 12.3:
    l = U(.45, .95)
    F.tabla('Cordón', (x + .01, 44.2 + U(-.02, .02), VEREDA + U(0, .03)), (x + l - .02, 44.2 + U(-.02, .02), VEREDA + U(0, .03)), .24, .36, 'Cantera', 'Suelo', alabeo=.012)
    x += l


# ---------------------------------------------------------------- casas
# Fila izquierda: de sur a norte. Fila derecha: de norte a sur. Así la calle queda siempre a la derecha de p → q.
iz = lambda y: (eje(y) - 3.7, y)
de = lambda y: (eje(y) + 3.7, y)
P.casa('I1', iz(-4.4), iz(4.2), 3.15, 'Cal vieja', [('v', 1.2), ('p', 4.0), ('v', 6.4)], 'Zocalo almagre', 'Puerta verde')
P.casa('I2', iz(4.2), iz(12.6), 3.50, 'Cal celeste', [('p', 1.3), ('v', 4.0), ('v', 6.3)], 'Zocalo azul')
P.casa('I3', iz(12.6), iz(19.2), 2.95, 'Adobe pelado', [('v', 1.1), ('p', 3.9)], None, 'Puerta parda', sin_cruz=True)
caida = P.casa('I4', iz(19.2), iz(27.2), 3.25, 'Cal rosada', [('v', 1.3), ('p', 3.5), ('v', 5.8)], None, rota=True)
P.casa('I5', iz(27.2), iz(38.0), 3.60, 'Cal ocre', [('p', 1.4), ('v', 4.2), ('p', 6.6), ('v', 8.8)], 'Zocalo almagre', 'Puerta verde')
P.casa('D1', de(38.0), de(28.6), 3.45, 'Cal vieja', [('v', 1.4), ('p', 4.0), ('v', 6.7)], 'Zocalo azul', 'Puerta verde')
P.casa('D2', de(28.6), de(21.0), 3.05, 'Cal ocre', [('p', 1.6), ('v', 4.6)], None)
P.casa('D3', de(21.0), de(14.2), 3.55, 'Cal rosada', [('v', 1.1), ('p', 3.8)], 'Zocalo almagre')
vela = P.casa('D4', de(14.2), de(5.0), 3.10, 'Cal celeste', [('v', 1.4), ('p', 4.1), ('v', 6.7)], 'Zocalo azul', 'Puerta verde')
P.casa('D5', de(5.0), de(-4.4), 3.40, 'Adobe pelado', [('p', 2.0), ('v', 5.4)], None)
P.casa('E1', (-21.6, 45.6), (-11.4, 45.6), 3.35, 'Cal ocre', [('v', 2.0), ('p', 5.0), ('v', 7.8)], 'Zocalo almagre')
P.casa('E2', (-11.4, 45.6), (-1.6, 45.6), 3.70, 'Cal vieja', [('p', 1.4), ('v', 4.2), ('v', 7.0)], 'Zocalo azul', 'Puerta verde')
P.casa('E3', (-1.6, 45.6), (12.4, 45.6), 3.20, 'Cal rosada', [('v', 2.0), ('p', 5.0), ('v', 9.4)], None)

P.tapia('Tapia oeste', (eje(38) - 3.7 - 5.7, 38.0), (-21.6, 38.0), 2.5)
P.tapia('Tapia este', (12.4, 38.0), (eje(38) + 3.7 + 5.7, 38.0), 2.5)
P.tapia('Cierre oeste', (-21.4, 38.0), (-21.4, 45.6), 2.7)
P.tapia('Cierre este', (12.2, 45.6), (12.2, 38.0), 2.7)
f = P.tapia('Portón', (4.2, -4.6), (-4.2, -4.6), 3.3, (2.7, .02, 3.0, 2.75))
# Si la casona está en el recorrido, una hoja quedó abierta hacia adentro: por ahí se entra.
ABRE = math.radians(80.) if 'Casona' in exportar.Juego().recorrido.get('lugar', {}) else 0.
hoja = -f.d * math.cos(ABRE) - f.f * math.sin(ABRE)                     # de la bisagra (a 5,7 m) hacia la punta
cara = f.f * math.cos(ABRE) - f.d * math.sin(ABRE)
gira = lambda r, s, z: f(5.7, 0, z) + hoja * r + cara * s
for i in range(12):
    o, v = U(-.008, .008), U(-.008, .008)
    if i < 6:
        F.tabla('Hoja', f(2.7 + (i + .5) * .25, o, .0), f(2.7 + (i + .5) * .25, v, 2.66), .268, .05, 'Puerta parda', 'Tapias', arriba=f.f)
    else:
        F.tabla('Hoja', gira((11.5 - i) * .25, o, .0), gira((11.5 - i) * .25, v, 2.66), .268, .05, 'Puerta parda', 'Tapias', arriba=cara)
for h in (.45, 1.4, 2.35):
    F.tabla('Traba', f(2.72, .04, h), f(4.18, .04, h), .15, .045, 'Puerta parda', 'Tapias', arriba=f.f)
    F.tabla('Traba', gira(1.48, .04, h), gira(.02, .04, h), .15, .045, 'Puerta parda', 'Tapias', arriba=cara)
F.tabla('Dintel', f(2.4, .29, 2.78), f(6.0, .29, 2.76), .24, .2, 'Viga', 'Tapias', arriba=f.f)

# ---------------------------------------------------------------- la casa caída: el escondite
z = 'Casa I4'
P.losa('Piso', caida(.1, -.2, VEREDA), caida(caida.L - .1, -.2, VEREDA), caida(caida.L - .1, -5.5, VEREDA), caida(.1, -5.5, VEREDA), .3, 'Vereda', z)
F.tronco('Viga caída', caida(5.0, -4.9, VEREDA + .05), caida(6.6, -.6, 2.5), .085, .075, 'Viga', z, .03)
for i in range(6):
    a = U(5.2, 7.4)
    F.tabla('Tabla caída', caida(a, U(-5, -3.4), VEREDA + .04 + i * .015), caida(a + U(-.8, .4), U(-2.6, -1.4), VEREDA + U(.05, .5)), U(.14, .22), .03, 'Viga', z, alabeo=.02)
F.tabla('Hoja vencida', caida(3.55, -.30, VEREDA + .02), caida(3.42, -.42, VEREDA + 2.1), .56, .045, 'Puerta parda', z, arriba=caida.d, alabeo=.012)
for v in range(4):
    c = F.cascote('Cascote %d' % v, (.05, .09, .15, .24)[v], 'Cascote', 'Molde', modelo='Cascote %d' % v, sin_choque=v < 2)
    L = []
    while len(L) < (420, 170, 60, 16)[v]:
        if R.random() < .55:                                            # montón bajo el techo caído, con el paso libre de la puerta a la ventana
            a, k = R.normal(6.5, 1.0), U(-5.2, -1.0)
            if not 4.9 < a < 7.6 or (v > 1 and k > -1.6):
                continue
            q = caida(a, k, VEREDA + .28 * math.exp(-((a - 6.6) ** 2 + (k + 3.4) ** 2) / 1.1) * U(0, 1))
        else:                                                           # y migas al pie de las paredes
            if v == 3:
                continue
            y, l = U(-4, 37.5), 1 if R.random() < .5 else -1
            q = Vector((eje(y) + l * (3.36 - abs(R.normal(0, .13))), y, VEREDA + .01))
        L.append((*q, U(0, 360), U(.6, 1.3)))
    F.repetir(c, 'Escombro', L)
    c.location = L[0][:3]

for v in range(3):                                                      # la calle no es una alfombra: piedra suelta, más contra los bordes que en las huellas
    c = F.piedra('Piedra %d' % v, (0, 0, 0), (.022, .045, .085)[v], 'Cantera', 'Molde', .55, modelo='Piedra %d' % v, sin_choque=True)
    L = []
    while len(L) < (900, 320, 60)[v]:
        if R.random() < .72:
            y, u = U(-4.3, 38), U(-2.3, 2.3)
            x = eje(y) + u
        else:
            x, y, u = U(-21, 12), U(38.2, 44), 9.
        if abs(abs(u) - .72) > .2 and ruido(x, y, .9, 3.) > U(-.5, .4):
            L.append((x, y, altura(x, y) + .004, U(0, 360), U(.6, 1.4)))
    F.repetir(c, 'Piedras', L)
    c.location = L[0][:3]

# ---------------------------------------------------------------- la silla y la vela: alguien estaba acá recién
b = vela(5.95, .62, 0)
F.silla('Silla', b.x, b.y, VEREDA + .02, -72, 'Viga', 'Vela')
P.vela(vela(5.38, .98, VEREDA + .02))

# ---------------------------------------------------------------- postes y cables (sin luz: hay apagón)
postes = [(eje(12.) + 2.15, 12.), (eje(31.) + 2.15, 31.), (-6.6, 43.7), (eje(-3.) + 2.15, -3.)]
for x, y in postes:
    F.tronco('Poste', (x, y, -.3), (x + U(-.12, .12), y + U(-.1, .1), 7.1), .135, .095, 'Viga', 'Postes', .05, .05)
    F.tabla('Cruceta', (x - .7, y, 6.55), (x + .7, y, 6.58), .10, .09, 'Viga', 'Postes')
for a, b in ((postes[3], postes[0]), (postes[0], postes[1]), (postes[1], postes[2])):
    for k in (-.6, 0, .6):
        P.cable((a[0] + k, a[1], 6.66), (b[0] + k, b[1], 6.66), U(.35, .8))
for i, f, a in ((0, vela, 7.), (0, caida, 1.), (1, caida, 7.2)):
    P.cable((postes[i][0], postes[i][1], 6.2), f(a, .3, 3.1), U(.3, .6))

# ---------------------------------------------------------------- monte seco
F.arbol('Palo pelado', (-12.5, 34.6, 0), 9.5, 1.0, 'Ramas', 'Hoja seca', 'Monte', hojas=0)
F.arbol('Palo pelado 2', (9.8, 25.5, 0), 13., 1.0, 'Ramas', 'Hoja seca', 'Monte', hojas=0)
F.arbol('Palo pelado 3', (-12.5, 27.0, 0), 15., 1.0, 'Ramas', 'Hoja seca', 'Monte', hojas=0)
for v in range(3):
    m = F.mata('Mata %d' % v, (0, 0, 0), 30, (.16, .28, .42)[v], 'Zacate seco', 'Molde', ancho=.008, modelo='Mata %d' % v, sin_choque=True)
    L = []
    while len(L) < (170, 90, 26)[v]:
        y, l = U(-4, 37.6), 1 if R.random() < .5 else -1
        if noise.noise(Vector((y * .5, l * 9., v))) > U(-.2, .5):       # en la calle, contra el cordón
            x = eje(y) + l * (2.26 - abs(R.normal(0, .07)))
            L.append((x, y, altura(x, y) - .01, U(0, 360), U(.7, 1.3)))
    F.repetir(m, 'Monte', L)
    m.location = L[0][:3]

# ---------------------------------------------------------------- la carreta: sale cuando uno se acerca a la esquina, llega al cruce y ahí se apaga
Y = 41.4
# El camino sigue el suelo de verdad: los bueyes lo pisan. «baches» y «andar» hacen lo demás (juego_carreta.py).
piso = lambda x: sum(altura(x + d, Y + e) for d in (-.6, 0, .6, 2.4) for e in (-.6, .6)) / 8
F.camino('Carreta', [(x, Y + .1 * math.sin(x * .8), piso(x)) for x in np.linspace(-17.5, -5.6, 14)], andar='carreta', velocidad=.80, arranca='Silencio', espera=2.6, aparece=True, al_final='desaparece', funde=.35,
         para=10.3, pausa=13., mira=85., revela='linterna', atrae=.8)              # se detiene, se calla y mira; al que la alumbra le muestra la cara
P.carreta((-17.5, Y + .1 * math.sin(-17.5 * .8), piso(-17.5)), 0, 'Carreta')
# La luz va detrás de ella, a contraluz de quien mira: se ven las costillas, las ruedas y el bulto, no las caras.
# Lejos y muy abierta: con un cono de 70° se le ve el borde y parece el faro de un camión.
F.luz('Luz de la carreta', (-25.5, Y + .8, 3.4), 3000, 7000, 'SPOT', (-10., Y, .8), cono=150, radio=38., niebla=1.5, bulbo=30, recorre='Carreta')
# Un relleno flojo del lado de quien mira, que viaja con ella: sin él, el pelaje y el cráneo quedan en pura silueta.
F.luz('Relleno de la carreta', (-11.6, Y - 3., 1.7), 80, 3400, radio=9., niebla=0., bulbo=25, sin_sombra=True, recorre='Carreta')
F.volumen('SONIDO_A_Carreta', -18.5, -16.5, Y - 1, Y + 1, 0, 2, volumen=1., caida=42., recorre='Carreta')
# «No dobla en las esquinas: se calla, y se la oye en la otra calle»: vuelve a sonar, sola, por la calle donde está el jugador.
F.camino('Eco', [(0, -4., .0), (eje(12), 12., .0), (eje(24), 24., .0)], andar='carreta', velocidad=.80, arranca='fin:Carreta', espera=6., aparece=True, al_final='desaparece', funde=3.)
F.volumen('SONIDO_A_Carreta', -1, 1, -5, -3, 0, 1, volumen=.8, caida=34., recorre='Eco')
# Primero ladran todos los perros del pueblo a la vez. Después, en el mismo instante, se callan ellos, los grillos y el viento. Eso es lo que asusta; la carreta viene en ese silencio.
F.volumen('EVENTO_Cerca', -9, 5, 25, 37.5, -1, 4, suena='A_Perros', desde=[-34., 58., 2.], volumen=1.3, calla='noche', miedo=.35)
F.volumen('EVENTO_Silencio', -30, 30, -10, 60, -5, 12, tras='Cerca', espera=4.55, apaga='A_Grillos, A_Tejas, A_Rezo', funde=.12)
F.volumen('EVENTO_Calma', -9, 5, -4, 16, -1, 4, tras='fin:Eco', enciende='A_Grillos, A_Tejas', vuelve='noche', funde=9.)

# ---------------------------------------------------------------- marcas, sonido y vistas
F.vacio('INICIO', (.35, .6, altura(.35, .6)))
q = caida(4.1, -1.6, VEREDA)
for n, p in (('vela', vela(5.0, 1.0, VEREDA)), ('escondite', q), ('ventana', caida(1.8, -1.2, VEREDA)), ('esquina', Vector((eje(37.), 37., altura(eje(37.), 37.)))), ('otra_calle', Vector((-9., 42.6, altura(-9., 42.6)))), ('porton', Vector((0, -3.2, altura(0, -3.2))))):
    F.vacio('LUGAR_' + n, p)
F.volumen('SONIDO_A_Grillos', -8, 8, -5, 34, 0, 6, volumen=.38, caida=14.)
F.volumen('SONIDO_A_Tejas', -9, 9, -4, 36, 2, 8, volumen=.75, caida=10.)
# Un rosario adentro de una casa cerrada: se oye desde la calle; si uno se arrima a la puerta, se callan.
F.volumen('SONIDO_A_Rezo', -7.4, -5.6, 12.6, 14.6, .4, 2., volumen=1., caida=15., calla=3.4)
# La noche: cada voz desde su lugar, de vez en cuando (juego_noche.py).
F.volumen('VOZ_Perro_cerca', 26, 48, 6, 50, 1, 3, suena='A_Perro', cada='14 38', volumen=1.)
F.volumen('VOZ_Perro_lejos', -80, -45, -30, 40, 1, 3, suena='A_Perro', cada='26 70', volumen=1.)
F.volumen('VOZ_Aullido', -60, -30, 75, 100, 1, 3, suena='A_Aullido', cada='70 150', volumen=1.)
F.volumen('VOZ_Pocoyo', 17, 30, 14, 44, .3, 1.5, suena='A_Pocoyo', cada='18 46', volumen=.8, cerca=12.)
F.volumen('VOZ_Perrozompopo', -4.6, 4.2, 1, 33, 2.5, 3., suena='A_Perrozompopo', cada='20 55', volumen=.55, sigue=True, alcance='Suelto')
F.volumen('VOZ_Techo', 4.6, 6.4, 3, 32, 3.7, 4.2, suena='A_Techo', cada='40 85', volumen=1., sigue=True, atras=True, veces=4, alcance='Suelto')
F.volumen('VOZ_Campana', -60, -40, -70, -50, 14, 16, suena='A_Campana', cada='55 120', volumen=1., veces=1)
F.volumen('SONIDO_A_Dron', -21, 12, 30, 46, 0, 5, volumen=.45, caida=16.)
F.camara('inicio', (.35, .6, 1.62), (eje(26) + .3, 26., 1.75), 62)
F.camara('vela', (eje(8) - .4, 6.2, 1.62), vela(5.5, .5, .8), 60)
F.camara('escondite', caida(.95, -1.15, 1.60), caida(4.3, 2.6, 1.50), 66)
F.camara('casa_caida', (eje(18.5) + 1.7, 18.2, 1.62), caida(4.4, 0, 1.7), 66)
F.camara('esquina', (eje(33.) + .9, 33., 1.62), (-5.2, 45., 1.7), 64)
F.camara('atras', (eje(17) - .2, 17., 1.62), (.2, 0., 1.6), 62)
F.camara('carreta', (eje(33.) + .6, 34., 1.62), (-9., 41.4, 1.2), 62)
exportar.exportar('Calle')
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd() / 'Calle.blend'))      # para vistazo.py

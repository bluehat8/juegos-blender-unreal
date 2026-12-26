"""Casona colonial en ruinas, de noche: una sola luz fría detrás de una puerta, una figura a contraluz y el piso mojado que la refleja.
Muestra cómo se arma la estética de cinta de terror (clima «terror»). Ver references/estetica_terror.md.
  blender -b --factory-startup -P casona_terror.py
Con escaneos (Yeso, Piedra, Madera en Importar/Texturas) gana mucho; sin ellos funciona igual, con los colores de las recetas.
"""
import math
import sys
from pathlib import Path
AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str((AQUI if (AQUI / 'blender/formas.py').exists() else Path.home() / '.claude/skills/juegos-blender-unreal') / 'blender'))      # anda en la skill y copiado al juego
import bpy
import formas as F
import exportar
from mathutils import Vector, noise

F.limpiar()
F.semilla(31)
s = bpy.context.scene
s['clima'] = 'terror'
U = F.U
F.receta('Repello', tipo='superficie', escaneo='Yeso', metros=1.7, color=(.40, .39, .33), contraste=1.5, relieve=2., rugosidad=.05, variacion=.05, macro=.45, descascarado=.36, debajo=(.24, .21, .17), mugre=1., mojado=.2, grietas=1.2, blando=[.010, 2.2], suave=60)
F.receta('Pilar', tipo='superficie', escaneo='Yeso', metros=1.4, color=(.56, .54, .46), contraste=1.4, relieve=2.2, rugosidad=.05, macro=.3, descascarado=.24, debajo=(.33, .29, .24), mugre=.9, grietas=1.8, suave=50)
F.receta('Suelo', tipo='superficie', escaneo='Piedra', metros=1.6, color=(.30, .28, .24), contraste=1.2, relieve=2., rugosidad=.1, macro=.4, mugre=.9, mojado=.45, charcos=.12, suave=75)
F.receta('Cascote', tipo='superficie', escaneo='Yeso', metros=.9, color=(.31, .295, .26), contraste=1.3, relieve=1.8, variacion=.6, macro=.2, mugre=.7, mojado=.35, suave=30)
F.receta('Madera podrida', tipo='superficie', escaneo='Madera', metros=.8, color=(.22, .20, .165), contraste=1.8, relieve=2.5, rugosidad=.2, especular=.25, variacion=.4, macro=.3, mugre=.5, mojado=.5, duro=.004)
F.receta('Viga', tipo='superficie', escaneo='Madera', metros=1.1, color=(.15, .135, .11), contraste=1.8, relieve=2.5, rugosidad=.4, especular=.15, variacion=.3, macro=.3, mugre=.5, duro=.012, blando=[.012, 1.4])
F.receta('Agua quieta', tipo='superficie', color=(.05, .05, .045), rugosidad=.03, variacion=0., macro=0., macro_rugosidad=.02, suave=80)
F.receta('Bejuco', tipo='superficie', color=(.12, .11, .08), rugosidad=.9)
F.receta('Manto', tipo='superficie', color=(.035, .035, .035), rugosidad=1., especular=.1, suave=80)

# ---------------------------------------------------------------- suelo: hundido en el medio, con lomos de escombro contra las paredes
def altura(x, y):
    r = lambda k, z: noise.noise(Vector((x * k, y * k, z)))
    camino = math.exp(-((x + .55 + .15 * math.sin(y * .5)) / 1.25) ** 4)
    monton = max(0., .35 + r(.75, 9.)) * .30 + max(0., r(2.6, 3.)) * .10 + abs(r(6., 1.)) * .055 + abs(r(13., 7.)) * .02
    return monton * (1 - .93 * camino) + .022 * r(1.1, 4.) * camino - .062 * camino


LUGAR = exportar.Juego().recorrido.get('lugar', {})
DENTRO, SALE = 'Casona' in LUGAR, 'Prueba' in LUGAR            # unida a la calle (se entra por el portón) y a la laguna (se sale por el fondo)
F.terreno('Suelo', altura, -8.2, 8.4, -2.6, 16.8 if SALE else 16.2, .075, 'Suelo', 'Casona')
v = [(-1.75, .4, -.047), (1.0, .4, -.047), (1.0, 8.6, -.047), (-1.75, 8.6, -.047)]
F.malla('Charco', v, [(0, 1, 2, 3)], 'Agua quieta', 'Casona', sin_choque=True)          # plano: el borde lo dibuja el suelo que asoma
# ---------------------------------------------------------------- muros
P, G = -.80, .5                    # centro de la puerta; grueso de los muros
F.muro('Fondo', (-8, 9), (8, 9), 5.6, G, 'Repello', 'Casona', [(8 + P - .62, 0, 1.24, 2.42), (11.9, 1.45, 1.05, 2.3)], z=-.25, panza=.05)
F.muro('Oeste', (-8, 9), (-8, -2.4), 5.6, G, 'Repello', 'Casona', [(4.2, 1.1, 1.3, 1.9)], z=-.25, panza=.05)
F.muro('Este', (8, -2.4), (8, 9), 5.6, G, 'Repello', 'Casona', z=-.25, panza=.05)
F.muro('Atras', (8, -2.4), (-8, -2.4), 5.6, G, 'Repello', 'Casona', [(7.04, 0, 1.62, 3.0)] if DENTRO else [], z=-.25, panza=.05)
F.muro('Cuarto oeste', (-3.4, 16), (-3.4, 9), 4.4, .4, 'Repello', 'Casona', z=-.25, panza=.04)
F.muro('Cuarto este', (2.8, 9), (2.8, 16), 4.4, .4, 'Repello', 'Casona', z=-.25, panza=.04)
F.muro('Cuarto fondo', (2.8, 16), (-3.4, 16), 4.4, .4, 'Repello', 'Casona', [(1.7, 0, 1.2, 2.45)] if SALE else [], z=-.25, panza=.04)
F.caja('Techo del cuarto', (-3.8, 8.9, 4.1), (3.2, 16.4, 4.35), 'Viga', 'Casona')
for x in (P - .66, P + .66):       # marco de la puerta, vencido
    F.tabla('Jamba', (x, 8.70, -.05), (x + U(-.03, .03), 8.70, 2.24), .15, .10, 'Viga', 'Casona', arriba=(0, -1, 0), alabeo=.02)
F.tabla('Dintel', (P - .80, 8.70, 2.24), (P + .82, 8.70, 2.20), .17, .10, 'Viga', 'Casona', arriba=(0, -1, 0), alabeo=.02)

# ---------------------------------------------------------------- pilares, corredor alto y techo
for n, x, y, h, a in (('cerca izquierda', -3.35, 4.1, 5.5, .54), ('cerca derecha', 2.62, 3.3, 5.5, .58), ('lejos izquierda', -3.55, 6.9, 3.35, .42), ('lejos derecha', 2.15, 6.3, 3.35, .46)):
    F.columna('Pilar ' + n, x, y, -.15, h, a, 'Pilar', 'Casona', gasta=.045)
F.tronco('Solera del corredor', (-8, 6.5, 3.52), (2.9, 6.4, 3.44), .20, .19, 'Viga', 'Casona', .02, .05)
for i in range(22):
    y = 6.35 + i * .125
    F.tabla('Piso alto', (-7.9, y, 3.74 + U(-.01, .01)), (2.7 + U(-.5, .3), y, 3.70 + U(-.01, .01)), .12, .035, 'Madera podrida', 'Casona')
for i in range(9):
    F.tronco('Viga del corredor', (-7.6 + i * 1.42, 6.4, 3.62), (-7.6 + i * 1.42, 8.8, 3.62), .07, .065, 'Viga', 'Casona', .01, .06)
for i in range(39):
    x = -7.8 + i * .27
    if F.R.random() > .13:
        F.tronco('Balaustre', (x, 6.42, 3.76), (x + U(-.05, .05), 6.42 + U(-.03, .03), 4.72), .026, .022, 'Pilar', 'Casona', .012, .15)
F.tronco('Pasamanos', (-7.9, 6.42, 4.76), (2.8, 6.40, 4.70), .045, .04, 'Viga', 'Casona', .02)
for i in range(13):
    x = -7.4 + i * 1.23
    if i not in (9, 10):
        F.tronco('Viga del techo', (x, -2.3, 5.32), (x + U(-.05, .05), 8.9, 5.32), .11, .10, 'Viga', 'Casona', .02, .07)
for i in range(58):                # tablas del techo: faltan varias y por ahí entra la noche
    y = -2.3 + i * .195
    b = 8. if not (24 < i < 47) else U(4.6, 6.)
    F.tabla('Techo', (-8, y, 5.46), (b, y, 5.46), .19, .03, 'Madera podrida', 'Casona')
    if b < 8 and F.R.random() < .5:
        F.tabla('Techo roto', (U(6.7, 7.2), y, 5.46), (8, y, 5.46), .19, .03, 'Madera podrida', 'Casona')

# ---------------------------------------------------------------- lo que quedó tirado
for i, (x0, y0, x1, y1) in enumerate(((-1.42, 2.2, -1.22, 5.5), (-1.14, 2.3, -.92, 5.6), (-1.0, 6.1, .5, 5.6), (-1.3, 7.1, .3, 6.2), (-.7, 7.3, .1, 6.6), (-2.6, 5.6, -1.2, 6.5), (1.5, 4.9, 2.6, 6.0), (-.9, 7.9, -.1, 7.3))):
    F.tabla('Tablón %d' % i, (x0, y0, max(-.03, altura(x0, y0)) + .02 + .012 * (i % 4)), (x1, y1, max(-.03, altura(x1, y1)) + .03), (.27, .25, .15, .13, .17, .20, .18, .12)[i], .035, 'Madera podrida', 'Casona', alabeo=.02)
for v in range(5):
    c = F.cascote('Cascote %d' % v, (.08, .15, .26, .045, .11)[v], 'Cascote', 'Molde', modelo='Cascote %d' % v, sin_choque=v in (0, 3))
    L = []
    while len(L) < (900, 240, 46, 2400, 420)[v]:
        x, y = U(-7.6, 7.6), U(-1.8, 8.6)
        k = abs(x + .45) / 7.6
        if F.R.random() < .03 + 1.9 * k ** 1.1 * (.5 + .9 * noise.noise(Vector((x * .8, y * .8, 9.)))):
            L.append((x, y, altura(x, y) + U(-.03, .015), U(0, 360), U(.6, 1.3)))
    F.repetir(c, 'Escombro', L)
    c.location = (*L[0][:2], altura(*L[0][:2]))
F.silla('Silla junto al pilar', 1.62, 6.5, altura(1.62, 6.5), 200, 'Madera podrida', 'Casona')
F.silla('Silla rota', 2.62, 2.35, altura(2.62, 2.35) - .03, 165, 'Madera podrida', 'Casona', 14)
for i in range(3):                 # banquito
    g = i * 2.094
    F.tronco('Pata de banco', (-2.5 + .17 * math.cos(g), 3.7 + .17 * math.sin(g), altura(-2.0, 2.6) - .02), (-2.5 + .10 * math.cos(g), 3.7 + .10 * math.sin(g), .44), .017, .016, 'Madera podrida', 'Casona', .004)
F.tubo('Asiento', [(-2.5, 3.7, .43), (-2.5, 3.7, .475)], [.17, .165], 'Madera podrida', 'Casona', 20, .03)
F.tabla('Mesa rota', (1.05, 4.35, .60), (1.95, 4.25, .52), .55, .035, 'Madera podrida', 'Casona', alabeo=.02)
for x, y in ((1.15, 4.15), (1.15, 4.55), (1.85, 4.10), (1.85, 4.45)):
    F.tronco('Pata de mesa', (x, y, altura(x, y) - .03), (x, y, .53), .025, .023, 'Madera podrida', 'Casona', .008)
for i in range(16):                # bejucos y cables colgando
    x, y, l = U(-6, 6.5), U(2.5, 7.5), U(.6, 2.6)
    P0 = [(x + .05 * noise.noise(Vector((i, k * .5, 0))), y + .05 * noise.noise(Vector((i, k * .5, 4))), 5.4 - l * k / 8) for k in range(9)]
    F.tubo('Bejuco', P0, [.007] * 9, 'Bejuco', 'Casona', 5, sin_choque=True)

# ---------------------------------------------------------------- la figura y la luz
F.figura('Figura', P - .13, 9.95, altura(P, 9.95), 2.12, 0, 'Manto', 'Figuras', etiquetas='silueta,cerca:4.5,lejos:16', sin_choque=True)
F.luz('Luz de atrás', (P + .55, 15.3, 3.2), 170, 7000, 'SPOT', (P, 9.0, .6), cono=70, radio=20., niebla=1., bulbo=9)
F.luz('Relleno del cuarto', (P - .5, 13.4, 2.1), 200, 6800, radio=7., niebla=18., bulbo=20)
F.luz('Halo de la puerta', (P + .1, 8.2, 1.5), 7, 6800, radio=2.6, niebla=26., bulbo=25, sin_sombra=True)      # la neblina que se enciende justo afuera de la puerta
F.luz('Cámara', (.1, -1.8, 2.2), 105, 5600, 'AREA', (0, 6, 1.3), tam=(1.2, .9), radio=15., niebla=0.)       # como el foco débil de una filmadora: apenas dibuja lo de cerca
F.luz('Noche por el techo', (6.2, 4.6, 5.9), 32, 8500, 'AREA', (6.3, 7.2, 1.), tam=(1.6, 3.), radio=9., niebla=.6)
F.vacio('INICIO', (.15, -1.2, altura(.15, -1.2)), giro=2)
for n, x, y in (('puerta', P, 8.2), ('cuarto', .8, 12.), ('rincon', 5.8, 7.4)):
    F.vacio('LUGAR_' + n, (x, y, altura(x, y)))
F.volumen('SONIDO_A_Dron', -8, 8, -2, 16, 0, 5, volumen=.7, caida=6.)
F.volumen('SONIDO_A_Viento', -8, 8, -2, 9, 3, 6, volumen=.35, caida=6.)
F.volumen('SONIDO_A_Hamaca', -5.4, -4.2, 6.6, 8., .8, 1.8, volumen=.8, caida=9., calla=2.2)         # se mece sola en lo oscuro; al acercarse, se queda quieta
F.volumen('VOZ_Techo_casona', -5.5, 5.5, 1., 15., 4., 4.6, suena='A_Techo', cada='35 80', volumen=1., sigue=True, atras=True, veces=5, alcance='Suelto')
F.volumen('VOZ_Perrozompopo_casona', -6., 6., 1., 8.5, 2.6, 3.2, suena='A_Perrozompopo', cada='18 50', volumen=.6, alcance='Suelto')
F.camara('referencia', (.12, -1.55, 1.62), (.05, 6., 1.60), 60)
F.camara('figura', (-.6, 5.0, 1.6), (P, 9.95, 1.5), 62)
F.camara('pilares', (-2.6, .2, 1.6), (4.6, 5.4, 1.5), 78)
exportar.exportar('Casona')
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd() / 'Casona.blend'))

"""Escena chica de ejemplo que usa todo: un rancho de adobe y palma junto a una laguna donde se puede bucear, con luna y un candil.
  blender -b --factory-startup -P escena_prueba.py                 (desde la carpeta que tiene juego.json)
Sirve para probar una instalación nueva y como modelo para escribir otras escenas. Está hecha solo con formas y colores: con
texturas escaneadas (campo «escaneo» de las recetas) y modelos reales gana muchísimo.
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
F.semilla(7)
s = bpy.context.scene
s['clima'] = 'noche_luna'
AGUA = -.45

# ---------------------------------------------------------------- materiales
F.receta('Adobe', tipo='superficie', color=(.55, .44, .33), rugosidad=.95, variacion=.04, macro=.35, mugre=.55, grietas=1.3, descascarado=.20, debajo=(.36, .26, .18), blando=[.012, 1.6], suave=60)
F.receta('Piso de tierra', tipo='superficie', color=(.36, .28, .20), rugosidad=.97, macro=.4, mugre=.45, grietas=1.)
F.receta('Barro', tipo='superficie', color=(.29, .23, .17), rugosidad=.93, macro=.5, mugre=.5, grietas=1.4, suave=80)
F.receta('Lodo del fondo', tipo='superficie', color=(.24, .23, .15), rugosidad=.9, macro=.4, suave=80)
F.receta('Zacate', tipo='hoja', color=(.36, .42, .17), rugosidad=.8, variacion=.6, traslucidez=.5, suave=80)
F.receta('Palma seca', tipo='superficie', color=(.40, .33, .23), rugosidad=.95, variacion=.9, macro=.3, mugre=.4, suave=80)
F.receta('Madera vieja', tipo='superficie', color=(.30, .24, .17), rugosidad=.9, especular=.2, variacion=.5, macro=.3, mugre=.6, grietas=1., duro=.004)
F.receta('Horcon', tipo='superficie', color=(.27, .21, .16), rugosidad=.95, especular=.2, variacion=.3, macro=.3, mugre=.6, grietas=1.6, suave=60)
F.receta('Hoja de monte', tipo='hoja', color=(.20, .30, .11), rugosidad=.6, variacion=.6, traslucidez=.6)
F.receta('Piedra', tipo='superficie', color=(.32, .31, .29), rugosidad=.9, macro=.35, mugre=.6, grietas=1.8, suave=50)
F.receta('Lata', tipo='superficie', color=(.42, .37, .33), rugosidad=.5, metalico=.9, macro=.3, duro=.002)
F.receta('Llama', tipo='emisivo', color=(1., .72, .36), nits=2600.)
F.receta('Manta', tipo='tela', color=(.70, .60, .46), rugosidad=.9, suave=80)


# ---------------------------------------------------------------- terreno y laguna
def suave(a, b, x):
    t = min(1., max(0., (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


ZANJA = 'Prueba' in exportar.Juego().recorrido.get('lugar', {})      # unida a la casona: un camino hundido corta el borde y llega hasta ella


def altura(x, y):
    n = noise.noise(Vector((x * .11, y * .11, 3.)))
    e = math.hypot((x - 22) / 14, (y - 1) / 12) + .10 * n
    orilla = max(abs(x - 9) / 33, abs(y - 1) / 25)
    z = .16 * n + .05 * noise.noise(Vector((x * .6, y * .6, 0))) - 4.7 * suave(1.08, .35, e) + 4.5 * suave(.72, 1.05, orilla) * (1 - ZANJA * suave(2.5, .75, abs(x - .6 - .7 * math.sin((y + 24) * .45))) * suave(-9., -14., y))
    plano = suave(1.6, .0, max(abs(x) - 3.6, abs(y - 1.4) - 4.6, 0.))       # apisonado alrededor del rancho
    return z * (1 - plano)


F.terreno('Suelo', altura, -24, 42, -24, 26, .5, lambda x, y, z, p: 'Lodo del fondo' if z < AGUA - .5 else 'Barro', 'Terreno')
F.volumen('AGUA_Laguna', 6.5, 37.5, -12.5, 14.5, -6.2, AGUA, agua='laguna', noche=.10, oleaje=.16)

# ---------------------------------------------------------------- rancho
Z, G, H = 'Rancho', .38, 2.45
F.caja('Contrapiso', (-3.4, -2.3, -.25), (3.4, 5.2, .06), 'Piso de tierra', Z)
F.muro('Frente', (-3, 0), (3, 0), H, G, 'Adobe', Z, [(2.45, 0, 1.0, 2.02), (.7, .95, .8, .8), (4.5, .95, .8, .8)], z=.04)
F.muro('Fondo', (3, 5), (-3, 5), H, G, 'Adobe', Z, [(2.6, .95, .8, .8)], z=.04)
F.muro('Costado oeste', (-3, 5), (-3, 0), H + .01, G, 'Adobe', Z, z=.04)
F.muro('Costado este', (3, 0), (3, 5), H + .01, G, 'Adobe', Z, [(2., .95, .8, .8)], z=.04)
for x in (-3.1, -1.05, 1.05, 3.1):
    F.tronco('Horcon %.1f' % x, (x, -2.1, -.2), (x + F.U(-.05, .05), -2.1, 2.12), .085, .07, 'Horcon', Z)
F.tronco('Solera', (-3.6, -2.1, 2.16), (3.6, -2.1, 2.16), .075, .065, 'Horcon', Z)
F.tronco('Cumbrera', (-3.7, 2.5, 4.42), (3.7, 2.5, 4.42), .08, .07, 'Horcon', Z)
for i in range(9):
    x = -3.5 + 7 * i / 8 + F.U(-.06, .06)
    F.tronco('Vara sur %d' % i, (x, -2.55, 1.96), (x + F.U(-.06, .06), 2.5, 4.36), .042, .034, 'Horcon', Z)
    F.tronco('Vara norte %d' % i, (x, 5.75, 2.22), (x + F.U(-.06, .06), 2.5, 4.36), .042, .034, 'Horcon', Z)
F.paja('Techo sur', ((-3.9, -2.75, 1.98), (3.9, -2.75, 1.98)), ((-3.9, 2.55, 4.55), (3.9, 2.55, 4.55)), 'Palma seca', Z)
F.paja('Techo norte', ((3.9, 5.95, 2.24), (-3.9, 5.95, 2.24)), ((3.9, 2.45, 4.55), (-3.9, 2.45, 4.55)), 'Palma seca', Z)
for lado in (-1, 1):       # culatas de vara sobre los costados
    for i in range(17):
        y = .15 + 4.7 * i / 16
        F.tronco('Culata %d %d' % (lado, i), (lado * 2.98, y, H - .02), (lado * 2.98, y, 4.38 - abs(y - 2.5) * .80), .045, .035, 'Horcon', Z, torcido=.012)
for i in range(5):
    F.tabla('Puerta tabla %d' % i, (-.44 + i * .2, 0, .09), (-.44 + i * .2, 0, 2.0), .195, .028, 'Madera vieja', 'Hojas', arriba=(0, 1, 0))
for z in (.4, 1.7):
    F.tabla('Puerta traba %.1f' % z, (-.52, .036, z), (.44, .036, z), .11, .025, 'Madera vieja', 'Hojas', arriba=(0, 1, 0))
hojas = list(F.coleccion('Hojas').objects)
for o in bpy.context.scene.objects:
    if o.type != 'EMPTY':
        o.select_set(o in hojas)
bpy.context.view_layer.objects.active = hojas[0]
bpy.ops.object.join()
p = bpy.context.view_layer.objects.active
p.name = 'Puerta del rancho'
s.cursor.location = (-.53, .0, 0)          # la bisagra
bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
p['puerta'] = -100.

# ---------------------------------------------------------------- muebles, candiles y cosas
F.tabla('Mesa', (-2.3, 3.6, .78), (-.9, 3.6, .78), .62, .04, 'Madera vieja', Z)
for x in (-2.2, -1.0):
    for y in (3.36, 3.84):
        F.tronco('Pata', (x, y, .04), (x, y, .75), .032, .03, 'Madera vieja', Z, torcido=.008)
F.tabla('Banca', (-2.4, -.55, .46), (-1.1, -.55, .46), .30, .05, 'Madera vieja', Z)
for x in (-2.25, -1.25):
    F.tabla('Pata de banca', (x, -.55, .05), (x, -.55, .42), .26, .05, 'Madera vieja', Z, arriba=(1, 0, 0))
F.tela('Manta colgada', ((1.3, 4.72, 1.95), (2.7, 4.72, 1.98)), 1.5, 'Manta', Z, 6, .04, sin_choque=True)


def candil(n, x, y, z, lm):
    F.tubo('Candil ' + n, [(x, y, z), (x, y, z + .07), (x, y, z + .10), (x, y, z + .15)], [.045, .043, .016, .010], 'Lata', Z, 16)
    F.tubo('Llama ' + n, [(x, y, z + .15), (x + .002, y, z + .165), (x + .003, y, z + .185), (x, y, z + .215)], [.004, .010, .008, .001], 'Llama', Z, 8)
    F.luz('Luz del candil ' + n, (x, y, z + .20), lm, 1950., ies='candil', etiquetas='llama', bulbo=1.2, radio=8.)


candil('de la mesa', -1.5, 3.6, .82, 60)
candil('del corredor', -1.8, -.52, .51, 45)

# ---------------------------------------------------------------- muelle
for i in range(24):
    x = 7.6 + i * .235
    F.tabla('Tabla de muelle', (x, -.75, .02 + F.U(-.006, .006)), (x, .75, .02 + F.U(-.006, .006)), .215, .04, 'Madera vieja', 'Muelle', alabeo=.012)
for x in (7.7, 9.5, 11.3, 13.0):
    for y in (-.66, .66):
        F.tronco('Pilote', (x, y, altura(x, y) - .4), (x + F.U(-.04, .04), y, F.U(.25, .8) if x > 9 else -.03), .075, .06, 'Horcon', 'Muelle')
for y in (-.55, .55):
    F.tronco('Larguero', (7.4, y, -.09), (13.2, y, -.09), .06, .055, 'Horcon', 'Muelle')

# ---------------------------------------------------------------- monte
libre = lambda x, y: altura(x, y) > AGUA + .12 and not (-4.6 < x < 4.6 and -4 < y < 6.6) and not (4 < x < 14 and -1.8 < y < 1.8) and not (abs(x) < 1.6 and y < 0)
for v in range(4):
    m = F.mata('Mata %d' % v, (0, 0, 0), 46, (.42, .6, .3, .75)[v], 'Zacate', 'Molde', modelo='Mata %d' % v, sin_choque=True, sin_sombra=v == 2)
    P = []
    while len(P) < 420:
        x, y = F.U(-20, 38), F.U(-20, 22)
        if libre(x, y) and noise.noise(Vector((x * .25, y * .25, 8.))) > F.U(-.5, .35):
            P.append((x, y, altura(x, y) - .02, F.U(0, 360), F.U(.7, 1.4)))
    F.repetir(m, 'Monte', P)
    m.location = (*P[0][:2], P[0][2])
for v, (alto, copa) in enumerate(((8.5, 1.0), (7., .8), (10., 1.2))):
    a = F.arbol('Arbol %d' % v, (0, 0, 0), alto, copa, 'Horcon', 'Hoja de monte', 'Molde', modelo='Arbol %d' % v)
    P = []
    while len(P) < 9:
        x, y = F.U(-21, 39), F.U(-21, 23)
        if libre(x, y) and max(abs(x - 9) / 33, abs(y - 1) / 25) > .58:
            P.append((x, y, altura(x, y) - .15, F.U(0, 360), F.U(.85, 1.3)))
    F.repetir(a, 'Monte', P)
    a.location = (*[(-8, 9), (6.2, 9.5), (-9.5, -6)][v], altura(*[(-8, 9), (6.2, 9.5), (-9.5, -6)][v]) - .15)
for i in range(16):
    g = F.U(0, 6.28)
    x, y = 22 + 14.5 * math.cos(g), 1 + 12.4 * math.sin(g)
    if abs(y) > 2:
        F.piedra('Piedra %d' % i, (x, y, altura(x, y) + .02), F.U(.15, .55), 'Piedra', 'Terreno')

# ---------------------------------------------------------------- marcas, sonido y vistas
F.vacio('INICIO', (.6, -9.5, altura(.6, -9.5)), giro=2)
for n, x, y, z in (('corredor', 1.5, -1.1, .06), ('adentro', .9, 2.6, .06), ('muelle', 12.4, 0, .04), ('detras', 0, 7.6, altura(0, 7.6)), ('orilla', 12., 10.5, altura(12., 10.5))):
    F.vacio('LUGAR_' + n, (x, y, z))
F.volumen('SONIDO_A_Grillos', -22, 40, -22, 24, -2, 8, volumen=.7, caida=10.)
F.volumen('SONIDO_A_Viento', -22, 40, -22, 24, 0, 12, volumen=.4, caida=10.)
F.volumen('SONIDO_A_Ranas', 7, 37, -12, 14, -1, 1, volumen=.8, caida=16.)
F.volumen('VOZ_Pocoyo', -20, 2, -22, -8, .3, 1.5, suena='A_Pocoyo', cada='14 40', volumen=.8, cerca=6.)
F.volumen('VOZ_Aullido', 50, 80, -30, 30, 1, 3, suena='A_Aullido', cada='60 140', volumen=1.)
F.volumen('SONIDO_A_Lago', 8, 36, -11, 13, -1, .6, volumen=.8, caida=9.)
F.volumen('AVISO', 14, 30, -7, 9, -6, -2.4, buceando=True)
F.volumen('NIEBLA_Laguna', 6, 38, -13, 15, -7, 6, den=.05, alt=.5, color=(.012, .020, .030), vol=1.)
F.camara('llegada', (1.4, -9.2, 1.75), (-.2, 0, 1.6))
F.camara('corredor', (3.1, -1.3, 1.65), (-2.4, -.4, 1.0), 85)
F.camara('adentro', (2.3, .7, 1.65), (-1.9, 3.7, 1.0), 85)
F.camara('muelle', (6.2, -1.6, 1.75), (17, 2.2, .3))
F.camara('bajo_el_agua', (17.5, -3.2, -3.6), (13.0, .3, -1.6), 90)
exportar.exportar(sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'Prueba')
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd() / 'Prueba.blend'))

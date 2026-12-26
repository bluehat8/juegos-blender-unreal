"""El candil que se lleva en la mano: malla, materiales y dónde arde la llama, listos para unreal/lib_unreal.py (candil()).
  blender -b --factory-startup -P candil.py                                  el de lata, hecho acá: un tarro con su mecha, como los del campo
  blender -b --factory-startup -P candil.py -- modelo.glb .30 0 0 .13        uno descargado: alto en metros y dónde va la llama (x, y, z desde la base)
Mide la luz de una llama, no la de un foco: el color y el temblor los pone juego_candil.py. Con «luz»: "candil" en juego.json, reemplaza a la linterna.
"""
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exportar
import formas as F

F.limpiar()
F.semilla(5)
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
F.receta('Lata vieja', tipo='superficie', color=(.40, .36, .31), rugosidad=.42, metalico=.92, macro=.4, mugre=.7, variacion=.25, grietas=.6, duro=.0008, suave=50)
F.receta('Lata tiznada', tipo='superficie', color=(.055, .048, .042), rugosidad=.8, metalico=.3, macro=.3, mugre=.6, suave=50)
F.receta('Soldadura', tipo='superficie', color=(.30, .29, .28), rugosidad=.35, metalico=.95, macro=.3, suave=80)
F.receta('Mecha', tipo='superficie', color=(.045, .036, .030), rugosidad=1., macro=.2, suave=80)
F.receta('Llama de candil', tipo='emisivo', color=(1., .56, .20), nits=5200.)
F.receta('Alma de la llama', tipo='emisivo', color=(1., .80, .48), nits=16000.)
F.receta('Brasa', tipo='emisivo', color=(1., .16, .03), nits=260.)


def torno(nombre, P, mat, lados=40, abolla=0., f=0.):
    """Un perfil (radio, z) que gira; abolla: cuánto se hunde la chapa a los golpes."""
    V, C = [], []
    for r, z in P:
        for k in range(lados):
            g = 2 * math.pi * k / lados
            q = r * (1 - abolla * max(0., noise.noise(Vector((math.cos(g) * 1.3 + f, math.sin(g) * 1.3, z * 22)))) * 2)
            V.append((q * math.cos(g), q * math.sin(g), z))
    n = len(P)
    C = [(i * lados + k, i * lados + (k + 1) % lados, (i + 1) * lados + (k + 1) % lados, (i + 1) * lados + k) for i in range(n - 1) for k in range(lados)]
    o = F.malla(nombre, V, C, mat, 'Candil')
    for p in o.data.polygons:
        p.use_smooth = True
    return o


if A:
    alto, llama = float(A[1]) if len(A) > 1 else .30, Vector([float(v) for v in A[2:5]]) if len(A) > 4 else None
    (bpy.ops.import_scene.fbx if A[0].lower().endswith('.fbx') else bpy.ops.import_scene.gltf)(filepath=A[0])
    P = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.context.view_layer.update()
    q = [o.matrix_world @ Vector(c) for o in P for c in o.bound_box]
    a, b = Vector([min(v[i] for v in q) for i in range(3)]), Vector([max(v[i] for v in q) for i in range(3)])
    M = Matrix.Scale(alto / (b.z - a.z), 4) @ Matrix.Translation(-Vector(((a.x + b.x) / 2, (a.y + b.y) / 2, a.z)))
    for o in P:
        o.data = o.data.copy()
        o.data.transform(M @ o.matrix_world)
        o.parent, o.matrix_world = None, Matrix.Identity(4)
    llama = llama or Vector((0, 0, alto * .45))
else:
    P = [torno('Tarro', [(.0, .001), (.034, .0), (.0375, .002), (.0375, .005), (.0355, .007), (.0355, .024), (.0350, .040), (.0355, .058), (.0355, .070), (.0375, .072), (.0375, .075), (.0350, .077)], 'Lata vieja', abolla=.05),
         torno('Tapa', [(.0352, .0765), (.030, .083), (.020, .092), (.011, .098), (.0085, .100)], 'Lata tiznada', abolla=.05, f=3.),
         torno('Pico', [(.0085, .099), (.0062, .102), (.0060, .124), (.0066, .1245), (.0050, .1245), (.0048, .116)], 'Lata tiznada', 24),
         torno('Cordón', [(.0350, .0745), (.0374, .0760), (.0352, .0785)], 'Soldadura', abolla=.02, f=7.),
         F.tubo('Mecha', [(0, 0, .112), (.0006, .0004, .124), (.0012, -.0006, .1295), (.0004, .0004, .1335)], [.0044, .0046, .0040, .0018], 'Mecha', 'Candil', 14, .12)]
    # El asa: una tira de la misma lata, doblada y soldada en dos puntos.
    L = [(-.0350, 0, .066), (-.047, 0, .069), (-.060, 0, .062), (-.066, 0, .046), (-.062, 0, .029), (-.050, 0, .018), (-.0352, 0, .016)]
    V = [Vector(p) + Vector((0, y, 0)) for p in L for y in (-.0085, .0085)]
    n = len(L)
    asa = F.malla('Asa', V + [p * 1. + Vector((.0011, 0, -.0006)) for p in V],
                  [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)] + [(2 * (n + i), 2 * (n + i) + 2, 2 * (n + i) + 3, 2 * (n + i) + 1) for i in range(n - 1)]
                  + [(2 * i, 2 * i + 2, 2 * (n + i) + 2, 2 * (n + i)) for i in range(n - 1)] + [(2 * i + 1, 2 * (n + i) + 1, 2 * (n + i) + 3, 2 * i + 3) for i in range(n - 1)], 'Lata vieja', 'Candil')
    s = asa.modifiers.new('s', 'SUBSURF')
    s.levels = s.render_levels = 2
    bpy.context.view_layer.update()
    asa.data = bpy.data.meshes.new_from_object(asa.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    asa.modifiers.clear()
    P += [asa, *[F.tubo('gota', [(-.0372, 0, z - .003), (-.0366, 0, z), (-.0372, 0, z + .003)], [.002, .0062, .002], 'Soldadura', 'Candil', 12, .2) for z in (.066, .016)]]
    llama = Vector((.0004, 0, .1325))
F.unir('Candil', P, (0, 0, 0), modelo='Candil', movil=True, sin_choque=True, sin_sombra=True)
# La llama, con el origen en su pie: el juego la estira, la tumba y la apaga. Por dentro, el alma más clara.
E = 1. if not A else max(.8, min(1.6, alto / .2))
forma = lambda k, h: ([Vector((0, 0, h * t)) for t in (0, .08, .22, .40, .60, .80, .93, 1.)], [k * r for r in (.0022, .0046, .0064, .0062, .0046, .0025, .0010, .0002)])
for n, k, h, m in (('Llama', 1., .044, 'Llama de candil'), ('Alma', .52, .027, 'Alma de la llama')):
    p, r = forma(k * E, h * E)
    F.unir(n, [F.tubo('l', p, r, m, 'Candil', 16)], (0, 0, 0), modelo=n, movil=True, sin_choque=True, sin_sombra=True).location = llama
F.unir('Brasa', [F.tubo('b', [(0, 0, -.004), (0, 0, -.001), (0, 0, .0012)], [.0030, .0032, .0010], 'Brasa', 'Candil', 10, .2)], (0, 0, 0), modelo='Brasa', movil=True, sin_choque=True, sin_sombra=True).location = llama
F.vacio('INICIO', (0, 0, 0))
exportar.exportar('Candil')
bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd() / 'Candil.blend'))

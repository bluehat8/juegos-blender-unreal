"""Dibuja las articulaciones sobre el personaje para revisarlas ANTES de ponerle el esqueleto (un codo corrido 2 cm se nota en cada animación).
Se escriben a mano en Importar/Personaje/articulaciones.json mirando la vista de frente y la de costado: {"hand_l": [x, y, z], ...}
en las unidades de la malla (mira a +X, izquierda en +Y, alto 1). Alcanza con el lado izquierdo si el personaje es simétrico (y → -y).
  blender -b --factory-startup -P articulaciones.py -- revisar.png
"""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from comun import Juego

TRONCO = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05', 'neck_01', 'neck_02', 'head']
LADO = ['clavicle', 'upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot', 'ball'] + ['%s_0%d' % (d, i) for d in ('thumb', 'index', 'middle', 'ring', 'pinky') for i in (1, 2, 3)] + [d + '_f' for d in ('thumb', 'index', 'middle', 'ring', 'pinky')]
D = Juego().dir_importar / 'Personaje'
J = json.loads((D / 'articulaciones.json').read_text('utf-8'))
for n in LADO:
    if n + '_l' in J and n + '_r' not in J:
        x, y, z = J[n + '_l']
        J[n + '_r'] = [x, -y, z]
falta = [n for n in TRONCO + [n + '_l' for n in LADO] if n not in J]
if falta:
    sys.exit('Faltan en articulaciones.json: ' + ', '.join(falta) + '\n(«_f» es la punta de cada dedo)')
(D / 'articulaciones.json').write_text(json.dumps(J, indent=1), 'utf-8')
bpy.ops.wm.open_mainfile(filepath=str(D / 'malla.blend'))
o = next(o for o in bpy.data.objects if o.type == 'MESH')
V = np.empty(len(o.data.vertices) * 3, 'f')
N = V.copy()
o.data.vertices.foreach_get('co', V)
o.data.vertices.foreach_get('normal', N)
m = np.array(o.matrix_world)
V, N = V.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3], N.reshape(-1, 3)
E, H, W = 1400, 1500, 1100
hoja = np.ones((H, W * 2, 3), 'f')
for k, (h, prof, luz) in enumerate(((1, 0, (.7, .4, .5)), (0, 1, (.3, .8, .5)))):          # de frente y de costado
    orden = np.argsort(V[:, prof])
    v, n = V[orden], N[orden]
    x, y = (k * W + W / 2 + v[:, h] * E * (1 if h else -1)).astype(int), (30 + v[:, 2] * E).astype(int)
    c = np.clip(n @ np.array(luz), 0, 1) * .7 + .2
    for a in (0, 1):
        for b in (0, 1):
            q = (y + a >= 0) & (y + a < H) & (x + b >= k * W) & (x + b < (k + 1) * W)
            hoja[y[q] + a, x[q] + b] = c[q, None]
    for nombre, p in J.items():
        i, j = int(k * W + W / 2 + p[h] * E * (1 if h else -1)), int(30 + p[2] * E)
        if 4 < j < H - 4 and k * W + 4 < i < (k + 1) * W - 4:
            hoja[j - 3:j + 4, i - 3:i + 4] = (1, 0, .2) if nombre.endswith(('_l', '_r')) else (0, .5, 1)
i = bpy.data.images.new('h', W * 2, H)
i.pixels.foreach_set(np.concatenate([hoja, np.ones((H, W * 2, 1), 'f')], 2).ravel())
i.filepath_raw, i.file_format = str(Path(sys.argv[sys.argv.index('--') + 1]).resolve()), 'PNG'
i.save()
print('articulaciones', len(J))

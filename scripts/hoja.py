"""Junta varias imágenes en una hoja, para revisar muchas capturas de un vistazo. Corre con Blender (no hace falta instalar nada):
  blender -b --factory-startup -P hoja.py -- salida.png columnas a.png b.png c.png ...
"""
import sys
from pathlib import Path
import bpy
import numpy as np

salida, col, *rutas = sys.argv[sys.argv.index('--') + 1:]
col, ims = int(col), []
for r in rutas:
    i = bpy.data.images.load(str(Path(r).resolve()))       # Blender necesita rutas completas
    w, h = i.size
    p = np.empty(w * h * 4, 'f')
    i.pixels.foreach_get(p)
    p = p.reshape(h, w, 4)[..., :3]
    k = max(1, round(w / 800))
    p = p[:h // k * k, :w // k * k].reshape(h // k, k, w // k, k, 3).mean((1, 3))
    ims.append(p)
H, W = max(p.shape[0] for p in ims) + 8, max(p.shape[1] for p in ims) + 8
fil = -(-len(ims) // col)
hoja = np.full((fil * H, col * W, 4), 1., 'f')
for n, p in enumerate(ims):
    y, x = (fil - 1 - n // col) * H + 4, n % col * W + 4
    hoja[y:y + p.shape[0], x:x + p.shape[1], :3] = p
o = bpy.data.images.new('hoja', col * W, fil * H)
o.pixels.foreach_set(hoja.ravel())
o.filepath_raw, o.file_format = str(Path(salida).resolve()), 'PNG'
o.save()
print('hoja', salida, '%dx%d' % (col * W, fil * H))

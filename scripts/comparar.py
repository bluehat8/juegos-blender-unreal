"""Compara una captura con la imagen de referencia: cuánta luz hay en cada nivel, el tinte, y las dos lado a lado.
  blender -b --factory-startup -P comparar.py -- referencia.jpg captura.png salida.png
Los números dicen hacia dónde corregir (más oscuro, más verde, menos contraste); si se parecen, lo que falta está en las formas y los materiales.
"""
import sys
from pathlib import Path
import bpy
import numpy as np

a = sys.argv[sys.argv.index('--') + 1:]
W, H, P = 960, 540, []
for r in a[:2]:
    i = bpy.data.images.load(str(Path(r).resolve()))
    i.scale(W, H)
    p = np.empty(W * H * 4, 'f')
    i.pixels.foreach_get(p)
    P.append(p.reshape(H, W, 4)[..., :3])
Q = (1, 10, 25, 50, 75, 90, 99)
L = [p @ np.array([.2126, .7152, .0722]) for p in P]
v = [np.percentile(l, Q) for l in L]
print('luz (0 a 1)   ' + ''.join('%7d%%' % q for q in Q))
for n, x in zip(('referencia', 'captura', 'diferencia'), (*v, v[1] - v[0])):
    print('%-14s' % n + ''.join('%8.3f' % k for k in x))
for n, p, l in zip(('referencia', 'captura'), P, L):
    s = p.reshape(-1, 3)
    m = s.mean(0)
    print('%-12s tinte R/V %.3f  A/V %.3f   saturación %.3f   muy claro %.1f%%   casi negro %.1f%%   grano %.4f' % (
        n, m[0] / m[1], m[2] / m[1], float((s.max(1) - s.min(1)).mean()), 100 * (l > .5).mean(), 100 * (l < .05).mean(), float(np.abs(np.diff(l, axis=1)).mean())))
o = bpy.data.images.new('par', W * 2 + 12, H)
z = np.ones((H, W * 2 + 12, 4), 'f')
z[:, :W, :3], z[:, W + 12:, :3] = P
o.pixels.foreach_set(z.ravel())
o.filepath_raw, o.file_format = str(Path(a[2]).resolve()), 'PNG'
o.save()
print('par', a[2])

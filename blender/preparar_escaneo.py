"""Pasa un escaneo descargado (zip o carpeta de Megascans/Fab, Poly Haven, ambientCG...) a Importar/Texturas con los nombres que espera el importador.
  blender -b --factory-startup -P preparar_escaneo.py -- "yeso_2k.zip" Yeso
En materiales.json, después: "escaneo": "Yeso". También anota el color medio, para poder teñirlo sin que se ensucie.
Los archivos los descarga la persona (piden cuenta) o se bajan con su permiso. No van al repositorio: se pueden usar en el juego, no repartir sueltos.
"""
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from comun import Juego

# Canal → cómo lo llama cada sitio. El orden importa: «nor_dx» antes que «nor».
CANALES = dict(Color=r'(base_?color|albedo|diff(use)?|_col(or)?)\b|_diff_|_color_', NormalDX=r'(nor(mal)?_?dx|normal_directx)', Normal=r'(nor(mal)?(_?gl)?)(?![a-z])', Roughness=r'(roughness|rough)', AO=r'(ambientocclusion|_ao)(?![a-z])', Alfa=r'(opacity|alpha|mask)(?![a-z])')
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if len(a) != 2 or not re.fullmatch(r'[A-Za-z0-9]+', a[1]):
    sys.exit(__doc__)
org, nombre, out = Path(a[0]).expanduser(), a[1], Juego().dir_importar / 'Texturas'
out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    if org.suffix.lower() == '.zip':
        with zipfile.ZipFile(org) as z:
            for i in z.infolist():
                if Path(i.filename).suffix.lower() in ('.jpg', '.jpeg', '.png', '.tif', '.tiff', '.exr', '.tga') and not i.is_dir():
                    (Path(tmp) / Path(i.filename).name).write_bytes(z.read(i))      # solo el nombre: un zip no elige dónde se escribe
        F = sorted(Path(tmp).iterdir())
    else:
        F = sorted(f for f in org.iterdir() if f.is_file())
    hay = {}
    for f in F:
        for c, e in CANALES.items():
            if c not in hay and re.search(e, f.stem.lower()):
                hay[c] = f
                break
    if 'NormalDX' in hay and 'Normal' in hay:
        del hay['NormalDX']
    if 'Color' not in hay:
        sys.exit('No encontré el color entre: ' + ', '.join(f.name for f in F))
    for c, f in hay.items():
        d = out / ('T_%s_%s' % (nombre, c))
        for v in (d.with_suffix('.jpg'), d.with_suffix('.png')):
            v.unlink(missing_ok=True)
        if f.suffix.lower() in ('.jpg', '.png'):
            d.with_suffix(f.suffix.lower()).write_bytes(f.read_bytes())
        else:
            i = bpy.data.images.load(str(f))
            if c != 'Color':
                i.colorspace_settings.name = 'Non-Color'
            i.file_format, i.filepath_raw = 'PNG', str(d.with_suffix('.png'))
            i.save()
    i = bpy.data.images.load(str(hay['Color']))
    p = np.empty(i.size[0] * i.size[1] * 4, 'f')
    i.pixels.foreach_get(p)
    m = [round(float(v), 4) for v in p.reshape(-1, 4)[:, :3].mean(0)]
    print('escaneo %s: %s, %d×%d, color medio %s' % (nombre, ', '.join(hay), *i.size, m))
    faltan = [c for c in ('Roughness', 'AO') if c not in hay]
    if 'Normal' not in hay and 'NormalDX' not in hay:
        faltan.append('Normal')
    if faltan:
        print('no trae:', ', '.join(faltan))
f = out / 'medias.json'
q = json.loads(f.read_text('utf-8')) if f.exists() else {}
q[nombre] = m
f.write_text(json.dumps(q, indent=1), 'utf-8')

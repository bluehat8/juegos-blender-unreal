"""Pasa un escaneo descargado (zip o carpeta de Megascans/Fab, Poly Haven, ambientCG...) a Importar/Texturas con los nombres que espera el importador.
  blender -b --factory-startup -P preparar_escaneo.py -- "yeso_2k.zip" Yeso
Con «relieve» al final, si solo hay color saca de ahí el relieve fino y la rugosidad (los modelos generados vienen así, y sin eso la piel parece plástico):
  … -- carpeta BueyNegro relieve
También acepta un modelo .glb: saca sus texturas (la malla se importa aparte, en la escena, y conserva su UV con la propiedad «modelo»).
En materiales.json, después: "escaneo": "Yeso". También anota el color medio, para poder teñirlo sin que se ensucie.
Los archivos los descarga la persona (piden cuenta) o se bajan con su permiso. No van al repositorio: se pueden usar en el juego, no repartir sueltos.
"""
import json
import re
import struct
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


def borroso(z, r):
    """Promedio en un cuadrado de lado 2r+1, tres veces: casi una campana. Da la vuelta en los bordes."""
    for _ in range(3):
        for e in (0, 1):
            c = np.cumsum(np.concatenate([np.take(z, range(-r - 1, 0), e), z, np.take(z, range(r), e)], e), e, dtype='f8')
            n = z.shape[e]
            z = ((np.take(c, range(2 * r + 1, 2 * r + 1 + n), e) - np.take(c, range(n), e)) / (2 * r + 1)).astype('f4')
    return z


def del_color(p, w, h, base):
    """Relieve y rugosidad a partir del color: lo claro sobresale, lo oscuro es grieta; las grietas brillan menos. Es una aproximación, solo para el detalle fino."""
    l = (p.reshape(h, w, 4)[..., :3] @ np.array([.3, .59, .11], 'f'))
    fino = l - borroso(l, max(2, w // 170))
    fino = np.clip(fino / (3 * fino.std() + 1e-6), -1, 1)
    z = (fino * .7 + borroso(fino, 1) * .6) * 1.5
    dx, dy = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / 2, (np.roll(z, -1, 0) - np.roll(z, 1, 0)) / 2
    k = 1 / np.sqrt(1 + dx * dx + dy * dy)
    for c, X in (('Normal', (-dx * k, -dy * k, k)), ('Roughness', (.74 - .16 * borroso(fino, 1),) * 3)):
        o = bpy.data.images.new(c, w, h)
        o.colorspace_settings.name = 'Non-Color'
        q = np.stack([*X, np.ones_like(l)], -1).astype('f4')
        if c == 'Normal':
            q[..., :3] = q[..., :3] * .5 + .5
        o.pixels.foreach_set(q.ravel())
        o.file_format, o.filepath_raw = 'PNG', str(base) + '_%s.png' % c
        o.save()


def de_glb(f, tmp):
    """Texturas del primer material de un .glb. La de brillo trae la oclusión en el rojo y la rugosidad en el verde: se separan."""
    b = f.read_bytes()
    n = struct.unpack_from('<I', b, 12)[0]
    q, bin0 = json.loads(b[20:20 + n]), 20 + n + 8
    m = q['materials'][0]
    p = m.get('pbrMetallicRoughness', {})

    def saca(t, nombre):
        i = q['images'][q['textures'][t['index']]['source']]
        v = q['bufferViews'][i['bufferView']]
        o = tmp / (nombre + ('.png' if 'png' in i.get('mimeType', '') else '.jpg'))
        o.write_bytes(b[bin0 + v.get('byteOffset', 0):bin0 + v.get('byteOffset', 0) + v['byteLength']])
        return o
    if 'baseColorTexture' in p:
        saca(p['baseColorTexture'], 'm_BaseColor')
    if 'normalTexture' in m:
        saca(m['normalTexture'], 'm_Normal')
    if 'metallicRoughnessTexture' in p:
        i = bpy.data.images.load(str(saca(p['metallicRoughnessTexture'], 'm_mezcla')))
        i.colorspace_settings.name = 'Non-Color'
        x = np.empty(i.size[0] * i.size[1] * 4, 'f')
        i.pixels.foreach_get(x)
        x = x.reshape(-1, 4)
        for c, k in (('Roughness', 1),) + ((('AO', 0),) if 'occlusionTexture' in m else ()):
            o = bpy.data.images.new(c, *i.size)
            o.colorspace_settings.name = 'Non-Color'
            o.pixels.foreach_set(np.c_[x[:, k], x[:, k], x[:, k], np.ones(len(x), 'f')].astype('f').ravel())
            o.file_format, o.filepath_raw = 'PNG', str(tmp / ('m_%s.png' % c))
            o.save()
        (tmp / Path(i.filepath).name).unlink()


a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if len(a) not in (2, 3) or not re.fullmatch(r'[A-Za-z0-9]+', a[1]):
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
    elif org.suffix.lower() == '.glb':
        de_glb(org, Path(tmp))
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
    if a[2:] == ['relieve'] and not {'Normal', 'NormalDX', 'Roughness'} & set(hay):
        del_color(p, *i.size, out / ('T_' + nombre))
        hay.update(Normal=None, Roughness=None)
        print('relieve y rugosidad: sacados del color')
    faltan = [c for c in ('Roughness', 'AO') if c not in hay]
    if 'Normal' not in hay and 'NormalDX' not in hay:
        faltan.append('Normal')
    if faltan:
        print('no trae:', ', '.join(faltan))
f = out / 'medias.json'
q = json.loads(f.read_text('utf-8')) if f.exists() else {}
q[nombre] = m
f.write_text(json.dumps(q, indent=1), 'utf-8')

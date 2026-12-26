"""Imagen rápida de cada cámara, para revisar formas antes de pasar a Unreal (la luz y los materiales de verdad se juzgan allá).
  blender -b Escena.blend -P vistazo.py -- carpeta [camara ...]      (el generador tiene que guardar el .blend al final)
Sirve igual para escenas de noche: aclara los colores oscuros y pone un cielo gris, así se ven los recortes. No dice nada del clima.
"""
import json
import math
import sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True

a = sys.argv[sys.argv.index('--') + 1:]
s, d = bpy.context.scene, Path(a[0]).resolve()
s.render.engine = 'BLENDER_WORKBENCH'
h = s.display.shading
h.light, h.color_type, h.show_cavity, h.show_shadows = 'STUDIO', 'MATERIAL', True, True
s.render.resolution_x, s.render.resolution_y = 1280, 720
s.render.image_settings.file_format = 'PNG'
# El mismo sombreado que sale exportado: sin esto, los muros ondulados parecen mosaicos.
rec = json.loads(s.get('recetas', '{}'))
if rec:
    from exportar import slug
    for me in {o.data for o in s.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and len(o.data.polygons)}:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(rec.get(slug(me.materials[0].name), {}).get('suave', 35)))
L = sorted(.2126 * m.diffuse_color[0] + .7152 * m.diffuse_color[1] + .0722 * m.diffuse_color[2] for m in bpy.data.materials if m.users)
s.view_settings.view_transform = 'Standard'
s.view_settings.exposure = min(2., max(0., math.log2(.22 / max(L[len(L) // 2], .02)))) if L else 0.
s.world = bpy.data.worlds.new('Vistazo')
s.world.color = [.13 / 2 ** s.view_settings.exposure * k for k in (.9, 1., 1.15)]
for c in [o for o in s.objects if o.type == 'CAMERA' and (len(a) < 2 or o.name in a[1:])]:
    s.camera, s.render.filepath = c, str(d / (c.name + '.png'))
    bpy.ops.render.render(write_still=True)
    print('vista', c.name)

"""Imagen rápida de cada cámara, para revisar formas antes de pasar a Unreal (la luz y los materiales de verdad se juzgan allá).
  blender -b Escena.blend -P vistazo.py -- carpeta [camara ...]
"""
import sys
from pathlib import Path
import bpy

a = sys.argv[sys.argv.index('--') + 1:]
s, d = bpy.context.scene, Path(a[0]).resolve()
s.render.engine = 'BLENDER_WORKBENCH'
h = s.display.shading
h.light, h.color_type, h.show_cavity, h.show_shadows = 'STUDIO', 'MATERIAL', True, True
s.render.resolution_x, s.render.resolution_y = 1280, 720
s.render.image_settings.file_format = 'PNG'
for c in [o for o in s.objects if o.type == 'CAMERA' and (len(a) < 2 or o.name in a[1:])]:
    s.camera, s.render.filepath = c, str(d / (c.name + '.png'))
    bpy.ops.render.render(write_still=True)
    print('vista', c.name)

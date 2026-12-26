"""Hace T_Aviso.png, el cartel que recomienda la linterna (1024 × 192, letras blancas sobre negro).
  blender -b --factory-startup -P cartel.py -- "Encendé la linterna" F
"""
import sys
from pathlib import Path
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
from comun import Juego

a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['Encendé la linterna', 'F']
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
m = bpy.data.materials.new('Blanco')
m.use_nodes = True
m.node_tree.nodes.clear()
e, o = m.node_tree.nodes.new('ShaderNodeEmission'), m.node_tree.nodes.new('ShaderNodeOutputMaterial')
m.node_tree.links.new(e.outputs[0], o.inputs[0])


def texto(t, tam):
    c = bpy.data.curves.new(t, 'FONT')
    c.body, c.size, c.align_y = t, tam, 'CENTER'
    ob = bpy.data.objects.new(t, c)
    s.collection.objects.link(ob)
    c.materials.append(m)
    bpy.context.view_layer.update()
    return ob


f, t = texto(a[1], .62), texto(a[0], .62)
lf, lt = f.dimensions.x, t.dimensions.x
x = -(lf + .95 + lt) / 2
f.location.x, t.location.x = x + .22, x + lf + .95
c = bpy.data.curves.new('Tecla', 'CURVE')            # recuadro de la tecla
c.dimensions, c.bevel_depth, c.fill_mode = '3D', .018, 'FULL'
q = c.splines.new('POLY')
q.points.add(3)
for p, (i, j) in zip(q.points, ((0, -.42), (lf + .44, -.42), (lf + .44, .42), (0, .42))):
    p.co = (x + i, j, 0, 1)
q.use_cyclic_u = True
k = bpy.data.objects.new('Tecla', c)
c.materials.append(m)
s.collection.objects.link(k)
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C'))
cam.data.type, cam.location = 'ORTHO', (0, 0, 5)
cam.data.ortho_scale = max(8., lf + lt + 1.8)
s.collection.objects.link(cam)
s.camera = cam
s.world = bpy.data.worlds.new('Negro')
s.world.color = (0, 0, 0)
for n in (s.world.node_tree.nodes if s.world.node_tree else ()):
    if n.type == 'BACKGROUND':
        n.inputs[0].default_value = (0, 0, 0, 1)
s.render.resolution_x, s.render.resolution_y = 1024, 192
s.view_settings.view_transform = 'Standard'
s.render.image_settings.file_format, s.render.image_settings.color_mode = 'PNG', 'BW'
s.render.filepath = str(Juego().dir_importar / 'Texturas' / 'T_Aviso.png')
bpy.ops.render.render(write_still=True)
print('cartel', s.render.filepath)

"""Saca del proyecto el maniquí de Unreal (SKM_Manny_Simple) como FBX: es la base del esqueleto y de las animaciones propias.
  python sesion.py RUTA_DE_LA_SKILL/personaje/exportar_maniqui.py
El maniquí es contenido de Epic: se usa dentro del juego, no se sube a un repositorio."""
import json
import os
import unreal

D = json.load(open(JUEGO_JSON, encoding='utf-8'))['importar'] + '/Personaje'
os.makedirs(D, exist_ok=True)
op = unreal.FbxExportOption()
op.set_editor_property('collision', False)
op.set_editor_property('level_of_detail', False)
t = unreal.AssetExportTask()
for k, v in dict(object=unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple'), filename=D + '/SKM_Manny_Simple.fbx', automated=True, prompt=False,
                 replace_identical=True, exporter=unreal.SkeletalMeshExporterFBX(), options=op).items():
    t.set_editor_property(k, v)
ok = unreal.Exporter.run_asset_export_task(t)
with open(REGISTRO, 'w', encoding='utf-8') as f:
    f.write('maniquí exportado: %s\n%s' % (ok, 'LISTO' if ok else 'ERROR'))

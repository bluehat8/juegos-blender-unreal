"""Revisa todas las mallas del juego y les pone choque exacto y por los dos lados (importar_escena.py ya lo hace con las suyas).
Hace falta después de traer mallas a mano. Con Nanite, Unreal choca contra una copia simplificada: tapa pasos y abre paredes finas."""
import importlib
import sys
import traceback
import unreal as U

sys.path.insert(0, SKILL + '/unreal')
import lib_unreal as L
importlib.reload(L)
L.iniciar(JUEGO_JSON, REGISTRO)
try:
    n = c = 0
    for r in L.EAL.list_assets(L.G['C'], recursive=True):
        a = L.EAL.load_asset(r) if '/Mallas/' in r or '/Modelos/' in r else None
        if not isinstance(a, U.StaticMesh):
            continue
        n += 1
        s, b = a.get_editor_property('nanite_settings'), a.get_editor_property('body_setup')
        nan = s.get_editor_property('enabled')
        if b and b.get_editor_property('double_sided_geometry') and (not nan or s.get_editor_property('fallback_target') == U.NaniteFallbackTarget.PERCENT_TRIANGLES):
            continue
        L.malla_lista(a, nan)
        L.EAL.save_loaded_asset(a, False)
        c += 1
        if c % 20 == 0:
            U.SystemLibrary.collect_garbage()
    L.log('mallas', n, 'corregidas', c)
    L.log('LISTO')
except Exception:
    L.log('ERROR\n' + traceback.format_exc())
L.G['log'].close()

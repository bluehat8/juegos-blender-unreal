"""Une las escenas en un solo mundo caminable, <contenido>/Mapas/Recorrido, que carga y descarga cada una según dónde esté el jugador.
En juego.json:
  "recorrido": {"clima": "noche_luna", "inicio": "Pueblo", "siempre": ["Pueblo"], "lugar": {"Casona": [x, y, giro]},      («lugar»: el exportador la muda ahí)
                "cargar": {"Laguna": [[x0,x1,y0,y1,z0,z1], ...], "Cueva": [...]}}
Las cajas de «cargar» dicen DESDE dónde se ve o se pisa cada escena (con margen, y hasta el fondo si se bucea): fuera de ellas se descarga.
Las escenas quedan sin sol, inicio ni niebla propios (los pone Recorrido): para volver a verlas sueltas, reimportarlas con «importar».
"""
import importlib
import json
import os
import sys
import traceback
import unreal as U

sys.path.insert(0, SKILL + '/unreal')
import lib_unreal as L
importlib.reload(L)
L.iniciar(JUEGO_JSON, REGISTRO)
R = L.J['recorrido']
ESC = R['siempre'] + [n for n in R['cargar'] if n not in R['siempre']]
D = {n: json.load(open('%s/Escenas/%s.json' % (L.J['importar'], n), encoding='utf-8')) for n in ESC}


def preparar(n):
    L.les().load_level('%s/Mapas/%s' % (L.G['C'], n))
    q = 0
    for a in L.eas().get_all_level_actors():
        if str(a.get_folder_path()) in ('Clima', 'Jugador', 'Carga') and not a.get_actor_label().startswith('Exposición'):
            L.eas().destroy_actor(a)
            q += 1
    c = L.CLIMAS[D[n].get('clima', R['clima'])]
    if D[n].get('clima', R['clima']) != R['clima']:
        L.posproceso(c['ev'], c['sesgo'], D[n]['caja'], 'Exposición de ' + n, white_temp=c['blanco'])
    L.les().save_current_level()
    L.log(n, 'preparada, quitados', q)


def unir():
    for n in ESC:
        preparar(n)
    M = L.abrir_vacio('Recorrido')
    w = U.get_editor_subsystem(U.UnrealEditorSubsystem).get_editor_world()
    niebla = L.clima(R['clima'], R.get('clima_cambios', {}))
    L.linterna()
    if L.J.get('luz') == 'candil':
        L.candil()
    i = D[R['inicio']]['inicio']
    L.crear(U.PlayerStart, L.P(i['pos'][0], i['pos'][1], i['pos'][2] + 1.), U.Rotator(0, 0, -i.get('rumbo', 0.)), 'Inicio', 'Jugador')
    L.crear(U.CameraActor, L.P(*i['pos']) + U.Vector(0, 0, 160), nombre='Cámara de capturas', carpeta='Jugador')
    # Antes de sumar escenas: cada una que se suma pasa a ser la actual, la caja quedaría adentro de ella, y un mundo que apunta adentro de otro nivel no se guarda
    cajas = {n: [L.caja(U.LevelStreamingVolume, b, 'Carga de ' + n, 'Carga') for b in R['cargar'][n]] for n in ESC if n not in R['siempre']}
    for n in ESC:
        s = U.EditorLevelUtils.add_level_to_world(w, '%s/Mapas/%s' % (L.G['C'], n), U.LevelStreamingAlwaysLoaded if n in R['siempre'] else U.LevelStreamingDynamic)
        if n not in R['siempre']:
            L.poner(s, editor_streaming_volumes=cajas[n], initially_loaded=False, initially_visible=False, min_time_between_volume_unload_requests=2.)
        L.log('escena', n, s is not None)
    # save_current_level guardaría la última escena agregada, no el mundo: se guarda por su nombre, y se vuelve a abrir para contar lo que quedó
    ruta = '%s/Mapas/Recorrido' % L.G['C']
    if not U.EditorLoadingAndSavingUtils.save_map(w, ruta):
        raise RuntimeError('Unreal no quiso guardar el mundo unido: buscar «Can\'t save» en Saved/Logs')
    L.les().save_all_dirty_levels()
    L.les().load_level(ruta)
    w = U.get_editor_subsystem(U.UnrealEditorSubsystem).get_editor_world()
    hay = [l.get_path_name().split('.')[0].rsplit('/', 1)[-1] for l in U.EditorLevelUtils.get_levels(w)]
    L.log('mundo guardado con', *hay)
    if set(ESC) - set(hay):
        raise RuntimeError('el mundo unido no guardó estas escenas: %s' % sorted(set(ESC) - set(hay)))
    # Nieblas: las de cada escena, y la propia de las escenas con otro clima (adentro el cielo casi no ilumina: si no, se cuela por las paredes).
    zonas, aviso = [], None
    for n in ESC:
        zonas += D[n].get('nieblas', [])
        aviso = aviso or D[n].get('aviso')
        k = D[n].get('clima', R['clima'])
        if k != R['clima']:
            zonas.append({**L.CLIMAS[k]['niebla'], 'cajas': [D[n]['caja']], 'cielo': .12 if k == 'interior' else 1.})
    f = os.path.join(os.path.dirname(L.J['proyecto']), 'Content', 'Python', 'juego_datos.json')
    q = json.load(open(f, encoding='utf-8'))
    q.setdefault('mapas', {})['Recorrido'] = dict(niebla=niebla, zonas=zonas, aviso=aviso,
                                                     voces=[v for n in D for v in D[n].get('voces', [])], eventos={k: v for n in D for k, v in D[n].get('eventos', {}).items()}, caminos={k: v for n in D for k, v in D[n].get('caminos', {}).items()},
                                                     pisos={k: v['pisa'] for n in D for k, v in D[n]['materiales'].items() if v.get('pisa')})
    json.dump(q, open(f, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    L.mapa_de_inicio('Recorrido')


try:
    if not ESC:
        raise RuntimeError('juego.json no tiene «recorrido»: no hay nada para unir')
    unir()
    L.log('LISTO')
except Exception:
    L.log('ERROR\n' + traceback.format_exc())
L.G['log'].close()

"""Arma un mapa con lo que dejó blender/exportar.py: Escenas/<Escena>.fbx (mallas) y .json (materiales, luces, aguas, sonidos, cámaras).
Lo llama scripts/sesion.py, que pone ESCENA, PASOS (texturas, mallas, materiales, huesos, mapa o todo; «huesos» solo, para no reimportar todas las mallas por un animal), REGISTRO y JUEGO_JSON.
"""
import glob
import importlib
import json
import math
import os
import sys
import traceback
import unreal as U

sys.path.insert(0, SKILL + '/unreal')
import lib_unreal as L
importlib.reload(L)
L.iniciar(JUEGO_JSON, REGISTRO)
D = json.load(open('%s/Escenas/%s.json' % (L.J['importar'], ESCENA), encoding='utf-8'))
PASOS = {'texturas', 'mallas', 'materiales', 'mapa'} if PASOS == 'todo' else set(PASOS.split('+'))
MALLAS, MD = L.G['C'] + '/Mallas/' + ESCENA, 'Mallas/' + ESCENA
SIN_NANITE = ('agua', 'vidrio', 'velo')


def huesos():
    for q in D.get('esqueletos', []):
        L.esqueleto('%s/Escenas/%s_%s.fbx' % (L.J['importar'], ESCENA, q['nombre']), MALLAS, q, ESCENA + '/')


def nombre_real(k):
    # Unreal les antepone el nombre del archivo.
    return next((n for n in (ESCENA + '_' + k, k) if L.EAL.does_asset_exist(MALLAS + '/' + n)), None)


def mallas():
    f = '%s/Escenas/%s.fbx' % (L.J['importar'], ESCENA)
    t = U.AssetImportTask()
    L.poner(t, filename=f, destination_path=MALLAS, automated=True, replace_existing=True, save=True, options=L.opciones_fbx())
    L.AT.import_asset_tasks([t])
    listas = []
    for k, q in D['mallas'].items():
        n = nombre_real(k)
        a = L.EAL.load_asset(MALLAS + '/' + n) if n else None
        if not isinstance(a, U.StaticMesh):
            L.log('FALTA la malla', k, type(a).__name__)
            continue
        L.malla_lista(a, all(D['materiales'].get(m, {}).get('tipo') not in SIN_NANITE and not D['materiales'].get(m, {}).get('texturas', {}).get('Alfa') for m in q['materiales']))
        listas.append(a)
    # Guardar obliga a esperar el cálculo de esa malla: primero se piden todas (van en paralelo) y recién después se guardan.
    L.EAL.save_loaded_assets(listas, False)
    L.log('mallas', len(listas), 'de', len(D['mallas']))


def materiales():
    L.leer_medias()
    n = 0
    for k, r in D['materiales'].items():
        n += L.material(k, r, ESCENA) is not None
    L.log('materiales', n, 'de', len(D['materiales']))
    # Cada ranura de la malla lleva el nombre del material de Blender.
    for k, q in D['mallas'].items():
        nr = nombre_real(k)
        a = L.EAL.load_asset(MALLAS + '/' + nr) if nr else None
        if not a:
            continue
        SM = U.get_editor_subsystem(U.StaticMeshEditorSubsystem)
        for i, s in enumerate(a.get_editor_property('static_materials')):
            r = str(s.get_editor_property('imported_material_slot_name'))
            if D['materiales'].get(r, {}).get('tipo') == 'hoja':
                SM.enable_section_collision(a, False, 0, i)      # las hojas no frenan; el tronco sí
            m = L.cargar('Materiales/' + ESCENA + '/MI_' + (r if r in D['materiales'] else q['materiales'][min(i, len(q['materiales']) - 1)]))
            if m:
                a.set_material(i, m)
            else:
                L.log('SIN MATERIAL', k, r)
        L.EAL.save_loaded_asset(a, False)


def con_huesos(q):
    """Un animal con esqueleto. Queda en el primer cuadro: lo mueve juego_eventos.py según lo que avanza."""
    n = ESCENA + '_' + q['nombre']
    m, a = (L.EAL.load_asset(MALLAS + '/' + n + s) if L.EAL.does_asset_exist(MALLAS + '/' + n + s) else None for s in ('', '_Anim'))
    if not m or not a:
        raise RuntimeError('falta el esqueleto %s (corré el paso «mallas»)' % n)
    b = L.eas().spawn_actor_from_object(m, L.P(*q['pos']))
    w, x, y, z = q['giro']
    b.set_actor_rotation(U.Quat(-x, y, -z, w).rotator(), False)
    b.set_actor_label(q['nombre'])
    b.set_folder_path('Piezas')
    b.set_editor_property('tags', q['etiquetas'])
    c = b.skeletal_mesh_component
    c.set_animation_mode(U.AnimationMode.ANIMATION_SINGLE_NODE)
    d = c.get_editor_property('animation_data')
    L.poner(d, anim_to_play=a, saved_looping=False, saved_playing=False, saved_position=0.)
    c.set_editor_property('animation_data', d)
    c.set_collision_profile_name('NoCollision')


def colocar(k, q, p=None):
    a = L.eas().spawn_actor_from_object(L.EAL.load_asset(MALLAS + '/' + nombre_real(k)), L.P(*(p['pos'] if p else (0, 0, 0))))
    a.set_actor_label(p['nombre'] if p else k)
    a.set_folder_path(p.get('carpeta', 'Piezas') if p else 'Escena')
    c = a.static_mesh_component
    if p:
        # Blender → Unreal: la y cambia de signo, y con ella dos componentes del giro.
        w, x, y, z = p['giro']
        a.set_actor_rotation(U.Quat(-x, y, -z, w).rotator(), False)
        a.set_actor_scale3d(U.Vector(*p['escala']))
        if p.get('etiquetas'):
            a.set_editor_property('tags', p['etiquetas'])
    c.set_mobility(U.ComponentMobility.MOVABLE if p and p.get('movil') else U.ComponentMobility.STATIC)
    tipos = {D['materiales'].get(m, {}).get('tipo') for m in q['materiales']}
    if q.get('sin_choque') or tipos <= {'agua', 'velo'}:
        c.set_collision_profile_name('NoCollision')
    if q.get('sin_sombra') or tipos <= {'agua', 'vidrio', 'emisivo', 'pantalla'}:
        # La lámpara encendida no hace sombra: si no, tapa a la luz que tiene adentro.
        L.poner(c, cast_shadow=False)
    return a


def repetidas(k, q, P):
    """Muchas copias iguales (monte, piedras, sillas) en un solo actor: cientos de actores sueltos hacen lento todo."""
    a = L.crear(U.Actor, U.Vector(0, 0, 0), nombre=k + ' ×%d' % len(P), carpeta=P[0]['carpeta'])
    S, B = U.get_engine_subsystem(U.SubobjectDataSubsystem), U.SubobjectDataBlueprintFunctionLibrary
    h, _ = S.add_new_subobject(U.AddNewSubobjectParams(parent_handle=S.k2_gather_subobject_data_for_instance(a)[0], new_class=U.HierarchicalInstancedStaticMeshComponent))
    c = B.get_object(B.get_data(h))
    c.set_static_mesh(L.EAL.load_asset(MALLAS + '/' + nombre_real(k)))
    T = []
    for p in P:
        w, x, y, z = p['giro']
        T.append(U.Transform(L.P(*p['pos']), U.Quat(-x, y, -z, w).rotator(), U.Vector(*p['escala'])))
    c.add_instances(T, False, True)
    c.set_mobility(U.ComponentMobility.STATIC)
    if q.get('sin_choque'):
        c.set_collision_profile_name('NoCollision')
    if q.get('sin_sombra'):
        L.poner(c, cast_shadow=False)
    if c.get_instance_count() != len(P):
        L.log('ATENCIÓN: de', k, 'quedaron', c.get_instance_count(), 'copias de', len(P))


def datos():
    """Lo que el juego necesita saber de este mapa queda en Content/Python/juego_datos.json."""
    f = os.path.join(os.path.dirname(L.J['proyecto']), 'Content', 'Python', 'juego_datos.json')
    q = json.load(open(f, encoding='utf-8'))
    q.update(contenido=L.G['C'], paso=L.J['paso'], apuro=L.J['apuro'], luz=L.J.get('luz', 'linterna'), camara=L.J.get('camara', 1.), mano=L.J.get('mano', 1.), pasos=L.J.get('pasos', 1.))
    q.setdefault('mapas', {})[ESCENA] = dict(niebla=NIEBLA, zonas=D.get('nieblas', []), aviso=D.get('aviso'), eventos=D.get('eventos', {}), caminos=D.get('caminos', {}), voces=D.get('voces', []),
                                             pisos={k: v['pisa'] for k, v in D['materiales'].items() if v.get('pisa')})
    json.dump(q, open(f, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def mapa():
    global NIEBLA
    m = L.abrir_vacio(ESCENA)
    falta = [k for k in D['mallas'] if not nombre_real(k)]
    if falta:
        raise RuntimeError('faltan mallas (corré el paso «mallas»): %s' % falta[:6])
    sueltas = {p['malla'] for p in D['piezas']}
    for k, q in D['mallas'].items():
        if k not in sueltas:
            colocar(k, q)
    copias = {}
    for p in D['piezas']:
        copias.setdefault((p['malla'], p['movil'] or bool(p['etiquetas'])), []).append(p)
    for (k, propia), P in copias.items():
        if not propia and len(P) >= 8:
            repetidas(k, D['mallas'][k], P)
        else:
            for p in P:
                colocar(k, D['mallas'][k], p)
    for q in D.get('esqueletos', []):
        con_huesos(q)
    for q in D['luces']:
        L.luz(q)
    NIEBLA = L.clima(D.get('clima', 'noche_luna'), D.get('clima_cambios', {}))
    for q in D.get('exposiciones', []):
        L.posproceso(q['ev'], q.get('sesgo', 0.), q['caja'], 'Exposición de ' + q['nombre'])
    for q in D['aguas']:
        L.agua(q)
    for q in D['sonidos']:
        et = list(q.get('etiquetas', ())) + (['calla:%g' % q['calla']] if q.get('calla') else []) + ['vol:%g' % q.get('volumen', 1.)]
        L.sonido(q['nombre'], q['caja'], q.get('volumen', 1.), q.get('caida', 6.), etiquetas=et, apagado=bool(q.get('apagado')))
    L.alcances()
    L.sueltos({v['suena'] for v in D.get('voces', [])} | ({'A_Casco', 'A_Golpe', 'A_Cadena', 'A_Cruje', 'A_Chillido', 'A_Bufido'} if any(c.get('andar') == 'carreta' for c in D.get('caminos', {}).values()) else set()))
    if D['aguas']:
        L.sonido('A_Chapuzon', None, bucle=False)
    for n in sorted({s.strip() for e in D.get('eventos', {}).values() for s in str(e.get('suena', '')).split(',') if s.strip()}):
        L.sonido(n, None, bucle=False)
    if any(q.get('revela') for q in D.get('caminos', {}).values()):
        L.sonido('A_Revela', None, bucle=False)
    for f in sorted(glob.glob(os.path.join(L.G['SRC'], 'Sonidos', 'A_Paso_*.wav'))):
        L.sonido(os.path.basename(f)[:-4], None, bucle=False)
    L.linterna()
    if L.J.get('luz') == 'candil':
        L.candil()
    i = D['inicio']
    s = L.crear(U.PlayerStart, L.P(i['pos'][0], i['pos'][1], i['pos'][2] + 1.), U.Rotator(0, 0, -i.get('rumbo', 0.)), 'Inicio', 'Jugador')
    L.crear(U.CameraActor, L.P(*i['pos']) + U.Vector(0, 0, 160), nombre='Cámara de capturas', carpeta='Jugador')
    # Mallas que ya no están en Blender: quedan sin usar en la carpeta de esta escena.
    L.les().save_current_level()
    usados = {nombre_real(k) for k in D['mallas']} | {'%s_%s%s' % (ESCENA, q['nombre'], s) for q in D.get('esqueletos', []) for s in ('', '_Anim', '_Skeleton', '_PhysicsAsset')}
    for r in L.EAL.list_assets(MALLAS, recursive=False):
        n = r.split('/')[-1].split('.')[0]
        if n not in usados:
            L.EAL.delete_asset(MALLAS + '/' + n)
            L.log('malla vieja quitada', n)
    datos()
    if not L.J.get('recorrido'):
        L.mapa_de_inicio(L.J.get('inicio', ESCENA))
    L.log('mapa', ESCENA, 'actores', len(L.eas().get_all_level_actors()), 'piezas', len(D['piezas']), 'luces', len(D['luces']), 'aguas', len(D['aguas']))


try:
    if 'texturas' in PASOS:
        L.texturas()
    if 'mallas' in PASOS:
        mallas()
    if 'materiales' in PASOS or 'mallas' in PASOS:      # una malla reimportada pierde sus materiales
        materiales()
    if 'mallas' in PASOS or 'huesos' in PASOS:
        huesos()
    if 'mapa' in PASOS:
        mapa()
    L.EAL.save_directory(L.G['C'], True, True)
    L.log('LISTO')
except Exception:
    L.log('ERROR\n' + traceback.format_exc())
L.G['log'].close()

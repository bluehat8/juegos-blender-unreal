"""Biblioteca para armar mapas en Unreal desde Python (se usa dentro del editor).
Materiales maestros, importación de texturas y mallas, luces, clima, niebla, agua donde se puede bucear y sonido.
Medidas en metros y ejes de Blender (x este, y norte, z arriba): P() las pasa a centímetros y da vuelta la y.

Regla que evitó más problemas: los maestros y las instancias se ACTUALIZAN en el lugar, nunca se borran y se crean de nuevo.
Borrarlos deja sin material a los otros mapas que los usan (se ve un damero gris, o negro).
"""
import glob
import hashlib
import json
import math
import os
import re
import unreal

U = unreal
EAL, MEL, MP, S = U.EditorAssetLibrary, U.MaterialEditingLibrary, U.MaterialProperty, U.MaterialSamplerType
AT = U.AssetToolsHelpers.get_asset_tools()
J, G = {}, dict(log=None, C='', SRC='')


def iniciar(juego_json, registro):
    J.clear()
    J.update(json.load(open(juego_json, encoding='utf-8')))
    G.update(C=J['contenido'], SRC=J['importar'], log=open(registro, 'w', encoding='utf-8'))
    # Recién abierto, el editor todavía no indexó todos los archivos: sin esto, los que ya existen parecen no estar.
    U.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([G['C']], True)


def log(*a):
    s = ' '.join(str(x) for x in a)
    if G['log']:
        G['log'].write(s + '\n')
        G['log'].flush()
    U.log('[Juego] ' + s)


def eas():
    return U.get_editor_subsystem(U.EditorActorSubsystem)


def les():
    return U.get_editor_subsystem(U.LevelEditorSubsystem)


def cargar(ruta):
    p = G['C'] + '/' + ruta
    return EAL.load_asset(p) if EAL.does_asset_exist(p) else None


def P(x, y, z):
    return U.Vector(x * 100., -y * 100., z * 100.)


def poner(o, **kw):
    """Cambia propiedades; si una no existe en esta versión de Unreal lo anota y sigue."""
    for k, v in kw.items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:
            log('propiedad', type(o).__name__, k, str(e)[:120])


def crear(cls, donde, rot=None, nombre=None, carpeta=None, etiquetas=None):
    a = eas().spawn_actor_from_class(cls, donde, rot or U.Rotator(0, 0, 0))
    if nombre:
        a.set_actor_label(nombre)
    if carpeta:
        a.set_folder_path(carpeta)
    if etiquetas:
        a.set_editor_property('tags', list(etiquetas))
    return a


def caja(cls, b, nombre, carpeta=None):
    """Volumen que ocupa la caja b = (x0,x1,y0,y1,z0,z1), en metros."""
    x0, x1, y0, y1, z0, z1 = b
    a = crear(cls, P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), nombre=nombre, carpeta=carpeta)
    e = a.get_actor_bounds(False)[1]
    a.set_actor_scale3d(U.Vector((x1 - x0) * 50 / max(e.x, 1.), (y1 - y0) * 50 / max(e.y, 1.), (z1 - z0) * 50 / max(e.z, 1.)))
    return a


# ---------------------------------------------------------------- importar
def importar(rutas, destino, opciones=None, forzar=False):
    """Importa lo que cambió desde la última vez (compara la fecha del archivo)."""
    tareas, hechas = [], {}
    for r in rutas:
        nombre = os.path.splitext(os.path.basename(r))[0]
        a = EAL.load_asset(destino + '/' + nombre) if EAL.does_asset_exist(destino + '/' + nombre) else None
        fecha = '%d' % os.path.getmtime(r)
        hechas[nombre] = fecha
        if a and not forzar and EAL.get_metadata_tag(a, 'juego_fecha') == fecha:
            continue
        t = U.AssetImportTask()
        poner(t, filename=r, destination_path=destino, automated=True, replace_existing=True, save=True)
        if opciones:
            t.set_editor_property('options', opciones)
        tareas.append(t)
    if tareas:
        AT.import_asset_tasks(tareas)
    nuevos = [os.path.splitext(os.path.basename(t.get_editor_property('filename')))[0] for t in tareas]
    for n in nuevos:
        a = EAL.load_asset(destino + '/' + n) if EAL.does_asset_exist(destino + '/' + n) else None
        if a:
            EAL.set_metadata_tag(a, 'juego_fecha', hechas[n])
    return nuevos


def texturas():
    """Importar/Texturas → texturas del juego. El final del nombre dice qué es cada una:
    _Color · _Normal (convención OpenGL) · _NormalDX · _Roughness · _AO · _ARM (oclusión, rugosidad, metal) · _Alfa"""
    d, D = os.path.join(G['SRC'], 'Texturas'), G['C'] + '/Texturas'
    F = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.startswith('T_') and f.lower().endswith(('.png', '.jpg'))]
    for n in importar(F, D):
        t = EAL.load_asset(D + '/' + n) if EAL.does_asset_exist(D + '/' + n) else None
        if not t:
            log('FALTA la textura', n)
            continue
        if n.endswith(('_Normal', '_NormalDX')) or n in ('T_NormalPlano', 'T_AguaNormal', 'T_GrietasNormal'):
            poner(t, compression_settings=U.TextureCompressionSettings.TC_NORMALMAP, srgb=False, flip_green_channel=not n.endswith('DX'))
        elif n.endswith(('_Roughness', '_AO', '_ARM', '_Alfa')) or n in ('T_BlancoLineal', 'T_Causticas', 'T_Manchas', 'T_Raja'):
            poner(t, compression_settings=U.TextureCompressionSettings.TC_MASKS, srgb=False)
        elif n.startswith('T_Aviso'):
            poner(t, compression_settings=U.TextureCompressionSettings.TC_GRAYSCALE, srgb=False, mip_gen_settings=U.TextureMipGenSettings.TMGS_NO_MIPMAPS, never_stream=True)
        if n.startswith('T_Cielo'):
            poner(t, never_stream=True)       # se muestrea por dirección, no por UV: si no, queda cargada solo la versión borrosa
        EAL.save_loaded_asset(t)
    log('texturas', len(F))


def opciones_fbx():
    U.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX False')
    ui = U.FbxImportUI()
    # automated_import_should_detect_type: si queda en True, toma algunos modelos como esqueletos y no los importa como mallas.
    poner(ui, import_mesh=True, import_as_skeletal=False, import_materials=False, import_textures=False, import_animations=False,
          mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH, automated_import_should_detect_type=False)
    poner(ui.get_editor_property('static_mesh_import_data'), combine_meshes=False, generate_lightmap_u_vs=False, auto_generate_collision=False, convert_scene=True,
          convert_scene_unit=True, remove_degenerates=True, distance_field_resolution_scale=0., vertex_color_import_option=U.VertexColorImportOption.REPLACE, normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    return ui


def esqueleto(archivo, destino, q, prefijo=''):
    """Un FBX con esqueleto, malla y una animación (blender/exportar.py). Deja la malla con sus materiales y devuelve (malla, animación)."""
    ui = opciones_fbx()
    poner(ui, import_as_skeletal=True, import_animations=True, create_physics_asset=False, mesh_type_to_import=U.FBXImportType.FBXIT_SKELETAL_MESH, original_import_type=U.FBXImportType.FBXIT_SKELETAL_MESH)
    poner(ui.get_editor_property('skeletal_mesh_import_data'), convert_scene=True, convert_scene_unit=True, normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS, vertex_color_import_option=U.VertexColorImportOption.REPLACE)
    poner(ui.get_editor_property('anim_sequence_import_data'), animation_length=U.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME, convert_scene=True, convert_scene_unit=True)
    # Desde cero: al reemplazar, el esqueleto viejo conserva sus medidas.
    v = destino + '/' + os.path.basename(archivo)[:-4]
    for s in ('_Anim', '', '_PhysicsAsset', '_Skeleton'):
        if EAL.does_asset_exist(v + s):
            EAL.delete_asset(v + s)
    t = U.AssetImportTask()
    poner(t, filename=archivo, destination_path=destino, automated=True, replace_existing=True, save=True, options=ui)
    AT.import_asset_tasks([t])
    A = [EAL.load_asset(str(p)) for p in t.get_editor_property('imported_object_paths')]
    # Según la versión, el importador no menciona la animación: está al lado.
    n = os.path.basename(archivo)[:-4]
    A += [EAL.load_asset(r) for r in EAL.list_assets(destino, recursive=False) if r.split('/')[-1].split('.')[0].startswith(n)]
    m, a = (next((x for x in A if isinstance(x, c)), None) for c in (U.SkeletalMesh, U.AnimSequence))
    if not m or not a:
        log('FALTA', 'la malla' if not m else 'la animación', 'de', n, [type(x).__name__ for x in A])
        return None, None
    L = []
    for s in m.get_editor_property('materials'):
        k = str(s.get_editor_property('imported_material_slot_name')) if hasattr(s, 'imported_material_slot_name') else str(s.get_editor_property('material_slot_name'))
        i = cargar('Materiales/' + prefijo + 'MI_' + k)
        if not i:
            log('SIN MATERIAL', n, k)
        poner(s, material_interface=i)
        L.append(s)
    m.set_editor_property('materials', L)
    EAL.save_loaded_asset(m)
    b = m.get_bounds()
    # El tamaño del animal en movimiento, no el de la malla quieta: si la animación vino en otra unidad, se encoge hasta desaparecer.
    X = U.AnimPoseExtensions
    pose = X.get_anim_pose_at_time(a, a.get_play_length() / 2, U.AnimPoseEvaluationOptions())
    H = [X.get_bone_pose(pose, h, U.AnimPoseSpaces.WORLD).translation for h in X.get_bone_names(pose)]
    alto, largo = (max(getattr(p, e) for p in H) - min(getattr(p, e) for p in H) for e in ('z', 'x'))
    log('en movimiento, sus huesos ocupan %.0f cm de largo y %.0f de alto' % (largo, alto))
    if max(largo, alto) < .5 * max(b.box_extent.to_tuple()):
        raise RuntimeError('%s se encoge al animarse: la animación está en otra unidad que la malla' % n)
    log('esqueleto', n, '%.2f s' % a.get_play_length(), 'mide', [round(v, 1) for v in b.box_extent.to_tuple()], 'centro', [round(v, 1) for v in b.origin.to_tuple()])
    return m, a


def malla_lista(a, nanite=True):
    """Deja una malla lista para jugar: choque contra los triángulos reales y por los dos lados, y luz indirecta de los dos lados."""
    q = a.get_editor_property('body_setup')
    if q:
        poner(q, collision_trace_flag=U.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE, double_sided_geometry=True)
    s = a.get_editor_property('nanite_settings')
    poner(s, enabled=nanite)
    if nanite:
        # Con Nanite se choca contra una copia simplificada: tapa huecos y abre paredes finas. Se pide la copia completa.
        poner(s, fallback_target=U.NaniteFallbackTarget.PERCENT_TRIANGLES, fallback_percent_triangles=1., fallback_relative_error=0.)
    # Nanite se anota sin avisar y la malla se reconstruye una sola vez, con el ajuste de abajo: avisando cada cambio, cada malla se armaba tres veces.
    a.set_editor_property('nanite_settings', s, U.PropertyAccessChangeNotifyMode.NEVER)
    sm = U.get_editor_subsystem(U.StaticMeshEditorSubsystem)
    b = sm.get_lod_build_settings(a, 0)
    # El campo de distancia (lo usa la luz) es lo más lento, unos 5 s por malla: se importa sin él y se hace una sola vez, acá.
    poner(b, generate_distance_field_as_if_two_sided=True, distance_field_resolution_scale=1.)
    sm.set_lod_build_settings(a, 0, b)


# La versión se calcula al cargar el archivo, no al usarla: si alguien lo edita mientras Unreal importa, el material viejo quedaría anotado como nuevo.
VERSION = hashlib.md5(open(__file__, encoding='utf-8').read().split('# ' + '-' * 64 + ' nodos de material')[1].split('def material(')[0].encode()).hexdigest()[:12]


# ---------------------------------------------------------------- nodos de material
def nodo(m, cls, x, y, **kw):
    e = MEL.create_material_expression(m, getattr(U, 'MaterialExpression' + cls), x, y)
    for k, v in kw.items():
        e.set_editor_property(k, v)
    return e


def unir(a, b, entrada='', salida=''):
    MEL.connect_material_expressions(a, salida, b, entrada)


def num(m, nombre, v, x, y):
    return nodo(m, 'ScalarParameter', x, y, parameter_name=nombre, default_value=v)


def col(m, nombre, v, x, y):
    return nodo(m, 'VectorParameter', x, y, parameter_name=nombre, default_value=U.LinearColor(*(list(v) + [1.])[:4]))


def cte(m, v, x, y):
    return nodo(m, 'Constant', x, y, r=v)


def tex(m, nombre, t, tipo, x, y, uv=None):
    e = nodo(m, 'TextureSampleParameter2D', x, y, parameter_name=nombre, texture=cargar('Texturas/' + t), sampler_type=tipo)
    if uv:
        unir(uv, e, 'UVs')
    return e


def op(m, cls, a, b, x, y, sa='', sb=''):
    e = nodo(m, cls, x, y)
    unir(a, e, 'A', sa)
    unir(b, e, 'B', sb)
    return e


def mezcla(m, a, b, k, x, y, sa='', sb=''):
    e = op(m, 'LinearInterpolate', a, b, x, y, sa, sb)
    unir(k, e, 'Alpha')
    return e


def codigo(m, texto, entradas, tipo, x, y):
    """Nodo con HLSL. Cuidado con las palabras reservadas (line, point...) y con frac/lerp en vez de fract/mix."""
    e, ins = nodo(m, 'Custom', x, y), []
    for n in entradas:
        q = U.CustomInput()
        q.set_editor_property('input_name', n)
        ins.append(q)
    poner(e, inputs=ins, code=texto, output_type=getattr(U.CustomMaterialOutputType, 'CMOT_FLOAT%d' % tipo))
    for n, (a, s) in entradas.items():
        unir(a, e, n, s)
    return e


def sale(a, prop, salida=''):
    MEL.connect_material_property(a, salida, getattr(MP, 'MP_' + prop))


def expo(m, x, y):
    # Deshace la exposición automática: lo que se dibuja con esto (carteles, velo del agua) se ve siempre igual de claro.
    e = nodo(m, 'EyeAdaptationInverse', x, y)
    unir(cte(m, 1., x - 150, y), e, 'LightValueInput')
    unir(cte(m, 1., x - 150, y + 60), e, 'AlphaInput')
    return e


def variacion(m, base, x, y):
    """Nada queda parejo: cada pieza tiene su tono (rojo del color de vértice) y manchas grandes que también cambian la rugosidad."""
    vc, uno, dos = nodo(m, 'VertexColor', x - 900, y - 260), cte(m, 1., x - 900, y + 140), cte(m, 2., x - 900, y + 200)
    r = op(m, 'Subtract', op(m, 'Multiply', vc, dos, x - 750, y - 260, 'R'), uno, x - 620, y - 260)
    f1 = op(m, 'Add', op(m, 'Multiply', r, num(m, 'Variacion', 0., x - 750, y - 160), x - 500, y - 260), uno, x - 380, y - 260)
    nz = nodo(m, 'Noise', x - 750, y + 20)
    poner(nz, scale=.0035, levels=3, output_min=0., output_max=1., turbulence=False)
    unir(nodo(m, 'WorldPosition', x - 900, y + 20), nz, 'Position')
    n = op(m, 'Subtract', op(m, 'Multiply', nz, dos, x - 600, y + 20), uno, x - 480, y + 20)
    f2 = op(m, 'Add', op(m, 'Multiply', n, num(m, 'Macro', .05, x - 600, y + 110), x - 360, y + 20), uno, x - 250, y + 20)
    return op(m, 'Multiply', base, op(m, 'Multiply', f1, f2, x - 150, y - 120), x, y - 60), op(m, 'Multiply', n, num(m, 'MacroRugosidad', .06, x - 480, y + 160), x - 250, y + 160)


def limitar(m, a, x, y):
    e = nodo(m, 'Clamp', x, y)
    unir(a, e)
    return e


# ---------------------------------------------------------------- materiales maestros
def _ruina(m, base, rug):
    """El paso del tiempo, regulable de 0 a 1 (la fracción de superficie que ocupa): Descascarado (se cae el repello y se ve lo de abajo),
    Mugre (chorreaduras), Mojado (todo húmedo) y Charcos (agua quieta en lo horizontal, que refleja la luz). Grietas: rajaduras y poros del repello."""
    uv = nodo(m, 'TextureCoordinate', -1900, -1500)
    piso = nodo(m, 'ComponentMask', -1900, -1100, r=True, g=True, b=False, a=False)
    unir(nodo(m, 'WorldPosition', -2050, -1100), piso)
    s = [tex(m, 'Manchas%d' % i, 'T_Manchas', S.SAMPLERTYPE_MASKS, -1500, -1700 + i * 250, op(m, 'Divide', p, cte(m, k, -1900, -1400 + i * 60), -1700, -1700 + i * 250)) for i, (p, k) in enumerate(((uv, 4.3), (uv, 2.6), (piso, 640.), (uv, .73)))]
    cerca = op(m, 'Divide', uv, cte(m, 1.35, -1900, -1160), -1700, -2000)
    raja = tex(m, 'Raja', 'T_Raja', S.SAMPLERTYPE_MASKS, -1500, -2250, cerca)
    grieta = tex(m, 'GrietasNormal', 'T_GrietasNormal', S.SAMPLERTYPE_NORMAL, -1500, -2000, cerca)
    fuerza = num(m, 'Grietas', 0., -1500, -420)
    n = nodo(m, 'VertexNormalWS', -1500, -900)
    ch = codigo(m, 'return Charcos>.001?saturate((N.z-.8)*9)*smoothstep(0,.05,Q.b-(1-Charcos)+(Q.r-.5)*.06):0;', dict(N=(n, ''), Q=(s[2], 'RGB'), Charcos=(num(m, 'Charcos', 0., -1500, -820), '')), 1, -1200, -900)
    c = codigo(m, '''float u=1-Desc;float e=M.r+(D.r-.5)*.10+(F.r-.5)*.05-u;float pel=Desc>.001?smoothstep(0,.012,e):0;float filo=Desc>.001?exp(-abs(e)*46):0;
float3 c=lerp(Base,Debajo.rgb*(.62+.76*D.r),pel)*(1-.55*filo);c*=lerp(1,.50+.95*F.r,Mugre*.75);float s=Mugre*(.30*M.b+.95*smoothstep(.45,1,D.g)*smoothstep(.15,.9,M.b)+.35*smoothstep(.55,1,M.g));
c*=1-.86*saturate(s);c*=1-.72*Raja*saturate(Grietas);c*=lerp(1,.42,max(Mojado*.7,Ch));float r=lerp(max(Rug,pel*.92),Rug*.42,Mojado*(.45+.55*M.b));return float4(c,lerp(r,.035,Ch));''',
               dict(Base=(base, ''), Rug=(rug, ''), M=(s[0], 'RGB'), D=(s[1], 'RGB'), F=(s[3], 'RGB'), Raja=(raja, 'R'), Grietas=(fuerza, ''), Ch=(ch, ''), Desc=(num(m, 'Descascarado', 0., -1500, -740), ''), Mugre=(num(m, 'Mugre', 0., -1500, -660), ''), Mojado=(num(m, 'Mojado', 0., -1500, -580), ''),
                    Debajo=(col(m, 'Debajo', (.12, .09, .07), -1500, -500), '')), 4, -1000, -1200)
    a, b = nodo(m, 'ComponentMask', -800, -1200, r=True, g=True, b=True, a=False), nodo(m, 'ComponentMask', -800, -1100, r=False, g=False, b=False, a=True)
    unir(c, a)
    unir(c, b)
    return a, b, ch, grieta, fuerza


def _superficie(m, tela=False):
    poner(m, two_sided=True)                 # las paredes de una sola cara desaparecen vistas desde atrás
    if tela:
        poner(m, shading_model=U.MaterialShadingModel.MSM_CLOTH)
    uv = op(m, 'Divide', nodo(m, 'TextureCoordinate', -1400, 0), num(m, 'Metros', 1., -1400, 150), -1200, 60)
    c = tex(m, 'Color', 'T_Blanco', S.SAMPLERTYPE_COLOR, -1000, -300, uv)
    n = tex(m, 'Normal', 'T_NormalPlano', S.SAMPLERTYPE_NORMAL, -1000, 0, uv)
    r = tex(m, 'Rugosidad', 'T_BlancoLineal', S.SAMPLERTYPE_MASKS, -1000, 300, uv)
    o = tex(m, 'Oclusion', 'T_BlancoLineal', S.SAMPLERTYPE_MASKS, -1000, 600, uv)
    # Contraste: cuánto del dibujo del escaneo se conserva. Al teñir, las manchas se exageran: 0,2 a 0,5 las calma.
    base = mezcla(m, col(m, 'Media', (.5, .5, .5), -900, -520), c, num(m, 'Contraste', 1., -900, -430), -700, -560, sb='RGB')
    base, rr = variacion(m, op(m, 'Multiply', base, col(m, 'Tinte', (1, 1, 1), -700, -420), -500, -320), -200, -700)
    plano = nodo(m, 'Constant3Vector', -700, -60, constant=U.LinearColor(0, 0, 1, 1))
    rug = op(m, 'Add', op(m, 'Multiply', r, num(m, 'RugosidadMul', 1., -700, 330), -500, 300, 'R'), num(m, 'RugosidadSuma', 0., -700, 420), -350, 320)
    base, rug, charco, grieta, fuerza = _ruina(m, base, limitar(m, op(m, 'Add', rug, rr, -280, 380), -200, 320))
    sale(base, 'BASE_COLOR')
    n = mezcla(m, plano, n, num(m, 'Relieve', 1., -700, 80), -500, 0, sb='RGB')
    n = codigo(m, 'return normalize(float3(N.xy+G.xy*Fuerza,N.z));', dict(N=(n, ''), G=(grieta, 'RGB'), Fuerza=(fuerza, '')), 3, -400, 0)
    sale(mezcla(m, n, plano, charco, -300, 0), 'NORMAL')
    sale(rug, 'ROUGHNESS')
    sale(o, 'AMBIENT_OCCLUSION', 'R')
    sale(num(m, 'Metalico', 0., -300, 500), 'METALLIC')
    sale(num(m, 'Especular', .5, -300, 600), 'SPECULAR')
    sale(op(m, 'Multiply', base, num(m, 'Emision', 0., -500, -150), -300, -200), 'EMISSIVE_COLOR')
    if tela:
        sale(op(m, 'Multiply', base, num(m, 'Pelusa', .8, -300, 700), -100, 680), 'SUBSURFACE_COLOR')
        sale(num(m, 'Tela', .7, -300, 800), 'CUSTOM_DATA0')


def _modelo(m, hoja=False, alfa=False):
    """Modelos escaneados, con su propia UV: color, normal y ARM. Las hojas dejan pasar la luz."""
    poner(m, two_sided=True)
    if hoja:
        poner(m, shading_model=U.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    if alfa:
        poner(m, blend_mode=U.BlendMode.BLEND_MASKED)
    c = tex(m, 'Color', 'T_Blanco', S.SAMPLERTYPE_COLOR, -1200, -300)
    # Algunos modelos traen el relieve en la segunda UV.
    uv = mezcla(m, nodo(m, 'TextureCoordinate', -1600, 0, coordinate_index=0), nodo(m, 'TextureCoordinate', -1600, 100, coordinate_index=1), num(m, 'UVNormal', 0., -1600, 200), -1400, 30)
    n, r = tex(m, 'Normal', 'T_NormalPlano', S.SAMPLERTYPE_NORMAL, -1200, 0, uv), tex(m, 'ARM', 'T_BlancoLineal', S.SAMPLERTYPE_MASKS, -1200, 300)
    base, rr = variacion(m, op(m, 'Multiply', c, col(m, 'Tinte', (1, 1, 1), -1200, -500), -900, -320, 'RGB'), -500, -700)
    usa = num(m, 'UsaARM', 1., -1200, 560)
    sale(base, 'BASE_COLOR')
    sale(n, 'NORMAL', 'RGB')
    sale(limitar(m, op(m, 'Add', op(m, 'Multiply', r, num(m, 'RugosidadMul', 1., -900, 420), -700, 380, 'G'), rr, -550, 380), -420, 380), 'ROUGHNESS')
    sale(mezcla(m, cte(m, 1., -900, 240), r, usa, -700, 250, sb='R'), 'AMBIENT_OCCLUSION')
    sale(op(m, 'Multiply', r, usa, -700, 520, 'B'), 'METALLIC')
    if hoja:
        sale(op(m, 'Multiply', base, num(m, 'Traslucidez', .5, -500, -150), -300, -120), 'SUBSURFACE_COLOR')
    if alfa:
        sale(tex(m, 'Alfa', 'T_BlancoLineal', S.SAMPLERTYPE_MASKS, -1200, 750), 'OPACITY_MASK', 'R')


def _olas(m, x, y):
    xy = nodo(m, 'ComponentMask', x, y, r=True, g=True, b=False, a=False)
    unir(nodo(m, 'WorldPosition', x - 200, y), xy)
    v = []
    for i, (escala, vx, vy) in enumerate(((420., .018, .011), (170., -.03, .022))):
        p = nodo(m, 'Panner', x + 400, y + i * 200, speed_x=vx, speed_y=vy)
        unir(op(m, 'Divide', xy, cte(m, escala, x, y + 150 + i * 200), x + 200, y + i * 200), p, 'Coordinate')
        v.append(tex(m, 'Ondas%d' % i, 'T_AguaNormal', S.SAMPLERTYPE_NORMAL, x + 600, y + i * 250, p))
    return v


def _agua(m):
    poner(m, shading_model=U.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)
    a, b = _olas(m, -1200, 0)
    n = nodo(m, 'Normalize', 0, 150)
    unir(mezcla(m, nodo(m, 'Constant3Vector', -350, 250, constant=U.LinearColor(0, 0, 1, 1)), op(m, 'Add', a, b, -350, 100, 'RGB', 'RGB'), num(m, 'Oleaje', .35, -350, 350), -150, 150), n)
    sale(n, 'NORMAL')
    sale(num(m, 'Rugosidad', .03, 0, 300), 'ROUGHNESS')
    sale(col(m, 'Color', (.02, .10, .11), 0, -150), 'BASE_COLOR')
    o = nodo(m, 'SingleLayerWaterMaterialOutput', 300, 0)
    unir(col(m, 'Dispersion', (.0002, .0010, .0012), 0, 450), o, 'ScatteringCoefficients')      # por centímetro
    unir(col(m, 'Absorcion', (.0042, .0009, .0006), 0, 550), o, 'AbsorptionCoefficients')


def _vidrio(m):
    # Casi transparente de frente y más reflejante de costado.
    poner(m, blend_mode=U.BlendMode.BLEND_TRANSLUCENT, two_sided=True, translucency_lighting_mode=U.TranslucencyLightingMode.TLM_SURFACE_FORWARD_SHADING)
    f = nodo(m, 'Fresnel', -700, 150)
    poner(f, exponent=4., base_reflect_fraction=.04)
    sale(col(m, 'Tinte', (.9, .96, .97), -500, 0), 'BASE_COLOR')
    sale(op(m, 'Add', op(m, 'Multiply', f, num(m, 'OpacidadBorde', .55, -700, 260), -500, 180), num(m, 'Opacidad', .06, -700, 340), -350, 220), 'OPACITY')
    sale(num(m, 'Rugosidad', .02, -500, 420), 'ROUGHNESS')
    sale(num(m, 'Especular', 1., -500, 500), 'SPECULAR')


def _velo(m):
    # Mosquiteros, visillos y telas que dejan ver a través.
    poner(m, blend_mode=U.BlendMode.BLEND_TRANSLUCENT, two_sided=True, translucency_lighting_mode=U.TranslucencyLightingMode.TLM_SURFACE)
    t = col(m, 'Tinte', (1, 1, 1), -500, 0)
    sale(t, 'BASE_COLOR')
    sale(num(m, 'Opacidad', .35, -500, 150), 'OPACITY')
    sale(num(m, 'Rugosidad', .9, -500, 250), 'ROUGHNESS')
    sale(op(m, 'Multiply', t, num(m, 'Emision', 0., -500, 450), -300, 400), 'EMISSIVE_COLOR')


def _emisivo(m):
    poner(m, two_sided=True, shading_model=U.MaterialShadingModel.MSM_UNLIT)
    sale(op(m, 'Multiply', col(m, 'Tinte', (1, 1, 1), -500, 0), num(m, 'Intensidad', 10., -500, 150), -300, 50), 'EMISSIVE_COLOR')


def _pantalla(m):
    # Tela de lámpara encendida: la luz la atraviesa y cada pliegue brilla más de frente que de costado.
    poner(m, two_sided=True)
    t = col(m, 'Tinte', (1., .7, .5), -900, 360)
    c = codigo(m, 'float f=abs(dot(normalize(Nor),V));float t=.94+.06*sin(WP.z*21.)*sin((WP.x+WP.y)*17.);return Tinte.rgb*Intensidad*(.34+.66*pow(f,1.6))*t;',
               dict(Nor=(nodo(m, 'VertexNormalWS', -900, 0), ''), V=(nodo(m, 'CameraVectorWS', -900, 120), ''), WP=(nodo(m, 'WorldPosition', -900, 240), ''), Tinte=(t, ''), Intensidad=(num(m, 'Intensidad', 13., -900, 500), '')), 3, -300, 0)
    sale(c, 'EMISSIVE_COLOR')
    sale(t, 'BASE_COLOR')
    sale(cte(m, .85, -300, 300), 'ROUGHNESS')


def _submarino(m):
    """La vista bajo el agua: el color se pierde con la distancia (Beer-Lambert), la luz baja perdiendo rojo y hay cáusticas."""
    poner(m, material_domain=U.MaterialDomain.MD_POST_PROCESS, blendable_location=getattr(U.BlendableLocation, 'BL_SCENE_COLOR_BEFORE_BLOOM', None) or U.BlendableLocation.BL_BEFORE_TONEMAPPING)
    esc = nodo(m, 'SceneTexture', -1200, -200, scene_texture_id=U.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    nor = nodo(m, 'SceneTexture', -1200, 1250, scene_texture_id=U.SceneTextureId.PPI_WORLD_NORMAL)
    wp, cam = nodo(m, 'WorldPosition', -1500, 100), nodo(m, 'CameraPositionWS', -1200, 200)
    # La luz entra inclinada: el dibujo sigue al rayo refractado y así no se estira en rayas sobre las paredes.
    xy, t = codigo(m, 'return P.xy+P.z*float2(.62,.41);', dict(P=(wp, '')), 2, -1350, 350), []
    for i, (escala, vx, vy) in enumerate(((210., .021, .013), (155., -.017, .024))):
        p = nodo(m, 'Panner', -1000, 350 + i * 200, speed_x=vx, speed_y=vy)
        unir(op(m, 'Divide', xy, cte(m, escala, -1350, 450 + i * 150), -1150, 350 + i * 200), p, 'Coordinate')
        q = tex(m, 'Causticas%d' % i, 'T_Causticas', S.SAMPLERTYPE_MASKS, -800, 350 + i * 200, p)
        poner(q, mip_value_mode=U.TextureMipValueMode.TMVM_MIP_LEVEL, const_mip_value=1)
        t.append(q)
    sale(codigo(m, '''float3 v=WP-Cam;float L=length(v);float3 d=v/max(L,1e-3);
float s=d.z>1e-4?max(Cota-Cam.z,0)/d.z:1e8;float a=min(L,s);float3 c=Esc.rgb;
if(L<s){float h=max(Cota-WP.z,0)*Sol;float k=min(C0,C1)*2.0+C0*C1*6.0;c*=exp(-Aten.rgb*h*.55)*lerp(1.0,.55+k*2.6,Fuerza*exp(-h/520.0)*(.22+.78*saturate(Nor.z)));}
float3 t=exp(-Aten.rgb*a);return c*t+Velo.rgb*Inv*(1-t);''', dict(
        Esc=(esc, 'Color'), Nor=(nor, 'Color'), WP=(wp, ''), Cam=(cam, ''), Cota=(num(m, 'Cota', 0., -900, 700), ''), Aten=(col(m, 'Atenuacion', (.0042, .00115, .00095), -900, 800), ''),
        Velo=(col(m, 'Velo', (.05, .36, .42), -900, 950), ''), Inv=(expo(m, -900, -50), ''), C0=(t[0], 'R'), C1=(t[1], 'R'),
        Fuerza=(num(m, 'Causticas', .8, -900, 1100), ''), Sol=(num(m, 'Sol', 1., -900, 1180), '')), 3, -300, 100), 'EMISSIVE_COLOR')


def _bajo_lamina(m):
    """La superficie vista desde abajo: a más de 48,6° de la vertical refleja todo (ventana de Snell)."""
    poner(m, blend_mode=U.BlendMode.BLEND_TRANSLUCENT, shading_model=U.MaterialShadingModel.MSM_UNLIT)
    a, b = _olas(m, -1200, 0)
    r = codigo(m, '''float3 n=normalize(float3((A.xy+B.xy)*.32,1));float c=saturate(abs(dot(normalize(V),n)));float s=1.7769*(1-c*c);if(s>=1)return 1;
float t=sqrt(1-s);float p=(1.333*c-t)/(1.333*c+t);float q=(1.333*t-c)/(1.333*t+c);return .5*(p*p+q*q);''', dict(A=(a, 'RGB'), B=(b, 'RGB'), V=(nodo(m, 'CameraVectorWS', -600, 550), '')), 1, -300, 100)
    sale(limitar(m, r, -100, 100), 'OPACITY')
    br = op(m, 'Add', cte(m, .75, -450, 620), op(m, 'Multiply', a, cte(m, .5, -450, 560), -300, 560, 'R'), -150, 560)
    sale(op(m, 'Multiply', op(m, 'Multiply', col(m, 'Velo', (.05, .36, .42), -300, 700), expo(m, -300, 400), -100, 450), br, 50, 450), 'EMISSIVE_COLOR')


def _cinta(m):
    """La imagen de una cámara vieja: lente curva, foco blando, color lavado que se corre, negros levantados y grano. Va después de todo lo demás."""
    B = U.BlendableLocation
    poner(m, material_domain=U.MaterialDomain.MD_POST_PROCESS, blendable_location=getattr(B, 'BL_SCENE_COLOR_AFTER_TONEMAPPING', None) or getattr(B, 'BL_AFTER_TONEMAPPING', None))
    e = nodo(m, 'SceneTexture', -900, -200, scene_texture_id=U.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    P = dict(Curva=.10, Blando=1.1, Corrido=3., Color=.22, Negro=.105, Blanco=.78, Grano=.045, Borde=.35)
    ent = dict(Esc=(e, 'Color'), Tiempo=(nodo(m, 'Time', -900, 900), ''), Tinte=(col(m, 'Tinte', (.955, 1.03, .985), -900, 1000), ''), **{k: (num(m, k, v, -900, 80 * i), '') for i, (k, v) in enumerate(P.items())})
    sale(codigo(m, '''float2 t=View.ViewSizeAndInvSize.zw;float2 q=GetViewportUV(Parameters);float2 v=q*2-1;float a=t.y/t.x;float2 w=float2(v.x*a,v.y);
float r=dot(w,w)/(a*a+1);float2 p=v*(1+Curva*r*1.6)/(1+Curva*1.6)*.5+.5;float3 s=0;float3 c=0;float l=0;
for(int i=-2;i<=2;i++){float k=exp(-i*i*.5);float2 o=float2(i*Blando,0);float2 u=float2(0,i*Blando*.7);
s+=k*SceneTextureLookup(ClampSceneTextureUV(ViewportUVToSceneTextureUV(p+o*t,14),14),14,true).rgb;s+=k*SceneTextureLookup(ClampSceneTextureUV(ViewportUVToSceneTextureUV(p+u*t,14),14),14,true).rgb;
c+=k*SceneTextureLookup(ClampSceneTextureUV(ViewportUVToSceneTextureUV(p+float2(i*Corrido+Corrido,0)*t,14),14),14,true).rgb;l+=k;}
s/=2*l;c/=l;float3 K=float3(.2126,.7152,.0722);float y=dot(s,K);float3 f=max(y+(c-dot(c,K))*Color,0);f*=1-Borde*r*r;f=(Negro+f*(Blanco-Negro))*Tinte.rgb;
float2 g=floor(q/t*.5);float z=floor(fmod(Tiempo,64)*24);float n1=frac(sin(dot(g+z*1.37,float2(12.9898,78.233)))*43758.5453);float n2=frac(sin(dot(g+z*2.11+17,float2(39.346,11.135)))*24634.6345);
return saturate(f+(n1+n2-1)*Grano*(1.15-y)*2);''', ent, 3, -300, 0), 'EMISSIVE_COLOR')


def _aviso(m):
    poner(m, blend_mode=U.BlendMode.BLEND_TRANSLUCENT, shading_model=U.MaterialShadingModel.MSM_UNLIT, disable_depth_test=True, two_sided=True,
          translucency_pass=U.MaterialTranslucencyPass.MTP_AFTER_MOTION_BLUR, use_translucency_vertex_fog=False)
    sale(op(m, 'Multiply', expo(m, -700, 300), nodo(m, 'Constant3Vector', -700, 450, constant=U.LinearColor(.92, .88, .80, 1.)), -450, 300), 'EMISSIVE_COLOR')
    sale(op(m, 'Multiply', tex(m, 'Cartel', 'T_Aviso', S.SAMPLERTYPE_LINEAR_GRAYSCALE, -700, 0), num(m, 'Opacidad', 0., -700, 180), -450, 0, 'R'), 'OPACITY')


MAESTROS = dict(M_Superficie=_superficie, M_Tela=lambda m: _superficie(m, True), M_Modelo=_modelo, M_ModeloAlfa=lambda m: _modelo(m, False, True), M_Hoja=lambda m: _modelo(m, True),
                M_HojaAlfa=lambda m: _modelo(m, True, True), M_Agua=_agua, M_Vidrio=_vidrio, M_Velo=_velo, M_Emisivo=_emisivo, M_Pantalla=_pantalla, M_Submarino=_submarino, M_BajoLamina=_bajo_lamina, M_Cinta=_cinta, M_Aviso=_aviso)
CON_HUESOS = ('M_Superficie', 'M_Tela', 'M_Modelo', 'M_ModeloAlfa')
SIN_NANITE = ('M_Agua', 'M_Vidrio', 'M_Velo', 'M_Submarino', 'M_BajoLamina', 'M_Cinta', 'M_Aviso')


def maestro(nombre):
    """El maestro, hecho o puesto al día. Se rehace en el lugar solo cuando cambia este archivo."""
    ver, ruta = VERSION, 'Materiales/' + nombre
    m = cargar(ruta)
    if m and EAL.get_metadata_tag(m, 'juego_version') == ver:
        return m
    if m:
        MEL.delete_all_material_expressions(m)
    else:
        m = AT.create_asset(nombre, G['C'] + '/Materiales', U.Material, U.MaterialFactoryNew())
    if nombre not in SIN_NANITE:
        MEL.set_material_usage(m, U.MaterialUsage.MATUSAGE_NANITE)      # sin esta marca, la primera vez se ve gris azulado
    if nombre in CON_HUESOS:
        MEL.set_material_usage(m, U.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    MAESTROS[nombre](m)
    MEL.recompile_material(m)
    EAL.set_metadata_tag(m, 'juego_version', ver)
    EAL.save_loaded_asset(m)
    log('maestro', nombre)
    return m


def instancia(nombre, padre, numeros={}, colores={}, imagenes={}):
    mi = cargar('Materiales/' + nombre)
    if mi:
        MEL.clear_all_material_instance_parameters(mi)
    else:
        d, _, s = nombre.rpartition('/')
        mi = AT.create_asset(s, G['C'] + '/Materiales' + ('/' + d if d else ''), U.MaterialInstanceConstant, U.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, padre)
    for k, v in numeros.items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in colores.items():
        MEL.set_material_instance_vector_parameter_value(mi, k, U.LinearColor(*(list(v) + [1.])[:4]))
    for k, v in imagenes.items():
        MEL.set_material_instance_texture_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


def lin(c):
    """Color de pantalla (sRGB, 0 a 1) → lineal."""
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c]


def material(clave, r, escena=''):
    """Receta (de materiales.json, o lo que el exportador sacó del material de Blender) → instancia. Ver references/unreal.md."""
    t = r.get('tipo', 'superficie')
    c = lin(r.get('color', (.8, .8, .8)))
    n = (escena + '/' if escena else '') + 'MI_' + clave          # cada escena guarda los suyos: dos «Barro» con recetas distintas no se pisan
    if t in ('superficie', 'tela'):
        e = r.get('escaneo')
        im = {k: cargar('Texturas/T_%s_%s' % (e, f)) for k, f in (('Color', 'Color'), ('Normal', 'Normal'), ('Rugosidad', 'Roughness'), ('Oclusion', 'AO'))} if e else {}
        if e and not im['Normal']:
            im['Normal'] = cargar('Texturas/T_%s_NormalDX' % e)
        if e and not im['Color']:
            log('FALTA el escaneo', e, 'para', clave)
        media = lin(MEDIAS.get(e, (.5, .5, .5))) if e else (1, 1, 1)
        # Con escaneo, «color» es el tono medio que se busca; sin color, queda el del escaneo.
        tinte = [min(6., a / max(b, .02)) for a, b in zip(c, media)] if e and 'color' in r and im.get('Color') else ([1, 1, 1] if im.get('Color') else c)
        rug = r.get('rugosidad', .8)
        return instancia(n, maestro('M_Tela' if t == 'tela' else 'M_Superficie'), dict(
            Metros=r.get('metros', 1.), Contraste=r.get('contraste', 1.), Relieve=r.get('relieve', 1.), RugosidadMul=1. if im.get('Rugosidad') else 0., RugosidadSuma=r.get('rugosidad', 0.) if im.get('Rugosidad') else rug,
            Metalico=r.get('metalico', 0.), Especular=r.get('especular', .5), Emision=r.get('emision', 0.), Variacion=r.get('variacion', .10), Macro=r.get('macro', .08), MacroRugosidad=r.get('macro_rugosidad', .06),
            Descascarado=r.get('descascarado', 0.), Mugre=r.get('mugre', 0.), Mojado=r.get('mojado', 0.), Charcos=r.get('charcos', 0.), Grietas=r.get('grietas', .8 * r.get('mugre', 0.)),
            **(dict(Pelusa=r.get('pelusa', .8), Tela=r.get('tela', .7)) if t == 'tela' else {})), dict(Tinte=tinte, Media=media, Debajo=lin(r.get('debajo', (.38, .33, .28)))), {k: v for k, v in im.items() if v})
    if t in ('modelo', 'hoja'):
        im = {k: cargar('Texturas/' + v) for k, v in r.get('texturas', {}).items()}
        for k, v in im.items():
            if not v:
                log('FALTA la textura', r['texturas'][k], 'para', clave)
        return instancia(n, maestro(('M_Hoja' if t == 'hoja' else 'M_Modelo') + ('Alfa' if im.get('Alfa') else '')), dict(
            UsaARM=1. if im.get('ARM') else 0., RugosidadMul=r.get('rugosidad', 1. if im.get('ARM') else .75), UVNormal=r.get('uv_normal', 0.), Variacion=r.get('variacion', .10), Macro=r.get('macro', .06),
            **(dict(Traslucidez=r.get('traslucidez', .5)) if t == 'hoja' else {})), dict(Tinte=lin(r['tinte']) if 'tinte' in r else ([1, 1, 1] if im.get('Color') else c)), {k: v for k, v in im.items() if v})
    if t in ('emisivo', 'pantalla'):
        # nits: vela y candil 3000 en la llama; pantalla de lámpara 10 a 80; tubo fluorescente 300 a 600; luna 2500.
        return instancia(n, maestro('M_Pantalla' if t == 'pantalla' else 'M_Emisivo'), dict(Intensidad=r.get('nits', 20.)), dict(Tinte=c))
    if t == 'vidrio':
        return instancia(n, maestro('M_Vidrio'), dict(Opacidad=r.get('opacidad', .06), Rugosidad=r.get('rugosidad', .02)), dict(Tinte=c))
    if t == 'velo':
        return instancia(n, maestro('M_Velo'), dict(Opacidad=r.get('opacidad', .35), Emision=r.get('emision', 0.)), dict(Tinte=c))
    log('ATENCIÓN: tipo de material desconocido', t, 'en', clave)
    return None


MEDIAS = {}


def leer_medias():
    f = os.path.join(G['SRC'], 'Texturas', 'medias.json')
    MEDIAS.clear()
    MEDIAS.update(json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {})


# ---------------------------------------------------------------- luz
def perfil(nombre='pantalla'):
    """Perfil IES: cuánta luz sale en cada ángulo. Es lo que dibuja los arcos de una lámpara en la pared, y lo que más realismo da por menos trabajo."""
    s = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(max(0., min(1., (x - a) / (b - a))))
    F = dict(pantalla=lambda g: 105. + 900. * (1 - s(50., 66., g)) * (.72 + .28 * math.cos(math.radians(g))) + 520. * s(126., 143., g),      # velador con pantalla cónica
             campana=lambda g: 25. + 1000. * (1 - s(38., 62., g)),                                                                          # foco con campana, hacia abajo
             candil=lambda g: 60. + 420. * s(18., 60., g) * (1 - .35 * s(120., 175., g)))                                                    # llama: el propio candil tapa lo de abajo
    f = F[nombre]
    d, A = os.path.join(G['SRC'], 'Luces'), [2.5 * i for i in range(73)]
    os.makedirs(d, exist_ok=True)
    r = os.path.join(d, 'IES_%s.ies' % nombre)
    filas = lambda v: [' '.join('%.1f' % q for q in v[i:i + 10]) for i in range(0, len(v), 10)]
    t = '\n'.join(['IESNA:LM-63-2002', '[TEST] Juego', '[MANUFAC] Juego', '[LUMCAT] ' + nombre, 'TILT=NONE', '1 1000 1 %d 1 1 2 0 0 0' % len(A), '1 1 60'] + filas(A) + ['0'] + filas([f(q) for q in A])) + '\n'
    if not os.path.exists(r) or open(r).read() != t:
        open(r, 'w').write(t)
    importar([r], G['C'] + '/Luces')
    return cargar('Luces/IES_' + nombre)


def luz(q):
    """q: lo que exporta exportar.py por cada luz de Blender (tipo, pos, dir, der, lumenes, temp, radio, tam, cono, ies, etiquetas, niebla, sombra)."""
    A = dict(point=U.PointLight, spot=U.SpotLight, rect=U.RectLight)[q['tipo']]
    v = lambda d: U.Vector(d[0], -d[1], d[2])
    a = crear(A, P(*q['pos']), U.MathLibrary.make_rot_from_xy(v(q['dir']), v(q['der'])), q['nombre'], 'Luces', q.get('etiquetas'))
    c = a.get_component_by_class(U.LocalLightComponent)
    c.set_mobility(U.ComponentMobility.MOVABLE)
    poner(c, intensity_units=U.LightUnits.LUMENS, intensity=float(q['lumenes']), attenuation_radius=q['radio'] * 100., use_temperature=True, temperature=float(q['temp']), cast_shadows=q.get('sombra', True),
          volumetric_scattering_intensity=float(q.get('niebla', 1.)), light_color=U.Color(r=int(q['color'][0] * 255), g=int(q['color'][1] * 255), b=int(q['color'][2] * 255), a=255))
    if q['tipo'] == 'rect':
        poner(c, source_width=q['tam'][0] * 100., source_height=q['tam'][1] * 100.)
    else:
        poner(c, source_radius=q.get('bulbo', 4.))
        if q['tipo'] == 'spot':
            poner(c, inner_cone_angle=float(q['cono'][0]), outer_cone_angle=float(q['cono'][1]))
    if q.get('ies'):
        poner(c, ies_texture=perfil(q['ies']), use_ies_brightness=False, soft_source_radius=6.)
    return a


# Exposición (en EV100): casi fija. Con la automática abierta, lo oscuro se aclara solo y se pierde el clima. sesgo: + aclara, − oscurece.
CLIMAS = dict(
    noche_luna=dict(sol=dict(lux=.65, temp=7200., dir=(.42, .55, -.72), ancho=1.4), cielo=1.1, ev=(-.7, .1), sesgo=0., blanco=5600., saturacion=.74, niebla=dict(den=.018, alt=.12, color=(.010, .016, .028), desde=0., vol=1., albedo=(.80, .88, 1.), ext=1., corte=0., cielo=1.)),
    atardecer=dict(sol=dict(lux=7., temp=4300., dir=(.90, .28, -.235), ancho=1.2), cielo=1., ev=(-1., 12.), sesgo=.7, blanco=5600., niebla=dict(den=.012, alt=.2, color=(.55, .40, .34), desde=800., vol=0., albedo=(1., .92, .85), ext=1., corte=0., cielo=1.)),
    dia=dict(sol=dict(lux=75000., temp=5600., dir=(.40, .35, -.85), ancho=.6), cielo=1., ev=(9., 14.), sesgo=0., blanco=6000., niebla=dict(den=.008, alt=.2, color=(0., 0., 0.), desde=1500., vol=0., albedo=(1., 1., 1.), ext=1., corte=0., cielo=1.)),
    # Casa en ruinas de noche: adentro apenas se ve; manda una sola luz fuerte puesta a contraluz, detrás de una puerta o ventana.
    terror=dict(sol=dict(lux=.10, temp=7200., dir=(-.45, -.62, -.64), ancho=2.), cielo=.55, ev=(-2.1, -2.1), sesgo=0., blanco=6500., cinta={}, niebla=dict(den=.014, alt=.02, color=(.0012, .0016, .0015), desde=0., vol=1., albedo=(.86, 1., .95), ext=1.5, corte=0., cielo=1.)),
    interior=dict(sol=None, cielo=0., ev=(4.6, 6.4), sesgo=.35, blanco=5300., niebla=dict(den=.014, alt=.01, color=(.010, .008, .007), desde=0., vol=1., albedo=(1., .95, .92), ext=1., corte=0., cielo=1.)))


def clima(nombre, cambios={}):
    q = {**CLIMAS[nombre], **cambios}
    if q['sol']:
        s = q['sol']
        d = s['dir']
        a = crear(U.DirectionalLight, P(0, 0, 40), U.MathLibrary.make_rot_from_x(U.Vector(d[0], -d[1], d[2])), 'Luna' if nombre.startswith('noche') else 'Sol', 'Clima')
        c = a.get_component_by_class(U.DirectionalLightComponent)
        c.set_mobility(U.ComponentMobility.MOVABLE)
        poner(c, intensity=s['lux'], use_temperature=True, temperature=s['temp'], atmosphere_sun_light=True, light_source_angle=s['ancho'])
        crear(U.SkyAtmosphere, P(0, 0, 0), nombre='Atmósfera', carpeta='Clima')
        k = crear(U.SkyLight, P(0, 0, 20), nombre='Luz del cielo', carpeta='Clima').get_component_by_class(U.SkyLightComponent)
        k.set_mobility(U.ComponentMobility.MOVABLE)
        poner(k, real_time_capture=True, intensity=q['cielo'], lower_hemisphere_is_black=False)
    n = q['niebla']
    f = crear(U.ExponentialHeightFog, P(0, 0, 0), nombre='Neblina', carpeta='Clima', etiquetas=['neblina']).get_component_by_class(U.ExponentialHeightFogComponent)
    poner(f, fog_density=n['den'], fog_height_falloff=n['alt'], fog_inscattering_luminance=U.LinearColor(*n['color'], 1.), start_distance=n['desde'])
    extra = {}
    if q.get('cinta') is not None:
        mi = instancia('MI_Cinta', maestro('M_Cinta'), {k: v for k, v in q['cinta'].items() if k != 'Tinte'}, {k: v for k, v in q['cinta'].items() if k == 'Tinte'})
        w, W = U.WeightedBlendable(), U.WeightedBlendables()
        poner(w, weight=1., object=mi)
        W.set_editor_property('array', [w])
        extra = dict(weighted_blendables=W, film_grain_intensity=0., scene_fringe_intensity=0., vignette_intensity=.2, bloom_intensity=1.1)
    if 'saturacion' in q:                    # de noche el ojo casi no ve colores: con el color entero parece un atardecer
        extra['color_saturation'] = U.Vector4(q['saturacion'], q['saturacion'], q['saturacion'] * 1.08, 1.)
    posproceso(q['ev'], q['sesgo'], white_temp=q['blanco'], **extra)
    return n


def posproceso(ev, sesgo, zona=None, nombre='Posproceso', **otros):
    v = caja(U.PostProcessVolume, zona, nombre, 'Clima') if zona else crear(U.PostProcessVolume, P(0, 0, 2), nombre=nombre, carpeta='Clima')
    poner(v, unbound=not zona, priority=2. if zona else 0., blend_radius=220.)
    s = v.get_editor_property('settings')
    for k, x in {**dict(dynamic_global_illumination_method=U.DynamicGlobalIlluminationMethod.LUMEN, reflection_method=U.ReflectionMethod.LUMEN, auto_exposure_method=U.AutoExposureMethod.AEM_HISTOGRAM,
                        auto_exposure_min_brightness=ev[0], auto_exposure_max_brightness=ev[1], auto_exposure_bias=sesgo, auto_exposure_speed_up=1.8, auto_exposure_speed_down=1., bloom_intensity=.65,
                        vignette_intensity=.45, film_grain_intensity=.3, scene_fringe_intensity=.3, lumen_final_gather_quality=1.5, lumen_scene_lighting_quality=1.), **otros}.items():
        poner(s, **({k: x} if k == 'weighted_blendables' else {'override_' + k: True, k: x}))
    v.set_editor_property('settings', s)
    return v


# ---------------------------------------------------------------- agua
# color, dispersión y absorción de la superficie (por cm) · velo: color del agua a lo lejos · c: lo que se pierde por metro al bucear
AGUAS = dict(clara=dict(color=(.02, .10, .11), dis=(.0002, .0010, .0012), abs=(.0042, .0009, .0006), velo=(.05, .36, .42), c=(.42, .115, .095)),
             laguna=dict(color=(.02, .07, .04), dis=(.0008, .0016, .0009), abs=(.0060, .0026, .0046), velo=(.020, .060, .030), c=(.62, .30, .46)),
             lago=dict(color=(.03, .08, .09), dis=(.0008, .0014, .0015), abs=(.0050, .0018, .0018), velo=(.05, .14, .15), c=(.50, .22, .22)),
             mar=dict(color=(.01, .08, .11), dis=(.0002, .0008, .0011), abs=(.0046, .0010, .0007), velo=(.025, .17, .23), c=(.46, .16, .13)),
             pozo=dict(color=(.01, .02, .02), dis=(.0004, .0005, .0005), abs=(.0060, .0040, .0038), velo=(.004, .006, .006), c=(.34, .22, .20)))


def agua(q):
    """Un cubo vacío de Blender llamado AGUA_nombre → todo lo que hace falta para nadar ahí: volumen físico, superficie de los dos lados, vista sumergida y sonido apagado."""
    b, n = q['caja'], q['nombre']
    x0, x1, y0, y1, z0, z1 = b
    t, clave = {**AGUAS[q.get('agua', 'laguna')], **{k: q[k] for k in ('velo', 'c', 'color') if k in q}}, re.sub(r'\W', '', n)
    mar, tunel = q.get('agua') == 'mar', q.get('tunel')
    pr = 1. if mar else 2.
    v = caja(U.PhysicsVolume, b, n, 'Agua')
    poner(v, water_volume=True, priority=int(pr), fluid_friction=0., terminal_velocity=4000.,
          tags=(['mar'] if mar else []) + (['sup:%.1f' % (q['superficie'] * 100)] if 'superficie' in q else []) + (['aire:%.1f' % q['aire']] if 'aire' in q else []))
    noche = q.get('noche', 1.)      # de noche el agua lejana no brilla: se baja el velo
    mi = instancia('MI_Submarino_' + clave, maestro('M_Submarino'), dict(Cota=q.get('superficie', z1) * 100., Causticas=0. if tunel else q.get('causticas', .6 if mar else .85), Sol=0. if tunel else 1.),
                   dict(Velo=[k * noche for k in t['velo']], Atenuacion=[k / 100. for k in t['c']]))
    p = caja(U.PostProcessVolume, b, 'Vista bajo ' + n, 'Agua')
    s, w, W = p.get_editor_property('settings'), U.WeightedBlendable(), U.WeightedBlendables()
    poner(w, weight=1., object=mi)
    W.set_editor_property('array', [w])
    poner(s, weighted_blendables=W, override_auto_exposure_bias=True, auto_exposure_bias=q.get('expo', .1))
    p.set_editor_property('settings', s)
    poner(p, unbound=False, blend_radius=0., priority=4. + pr)
    if not tunel:
        for nombre, dz, giro, mat in (('Superficie de ', 0., 0, instancia('MI_Agua_' + clave, maestro('M_Agua'), dict(Oleaje=q.get('oleaje', .22), Rugosidad=.03), dict(Color=t['color'], Dispersion=t['dis'], Absorcion=t['abs']))),
                                      ('Lámina desde abajo de ', -.006, 180, instancia('MI_BajoLamina_' + clave, maestro('M_BajoLamina'), {}, dict(Velo=[k * .9 * noche for k in t['velo']])))):
            a = crear(U.StaticMeshActor, P((x0 + x1) / 2, (y0 + y1) / 2, z1 + dz), U.Rotator(giro, 0, 0), nombre + n, 'Agua')
            c = a.static_mesh_component
            c.set_static_mesh(EAL.load_asset('/Engine/BasicShapes/Plane'))
            c.set_material(0, mat)
            a.set_actor_scale3d(U.Vector(x1 - x0, y1 - y0, 1.))
            c.set_collision_profile_name('NoCollision')       # si no, se camina sobre el agua
            poner(c, cast_shadow=False)
    o = caja(U.AudioVolume, b, 'Oído bajo ' + n, 'Agua')
    z = o.get_editor_property('ambient_zone_settings')
    poner(z, exterior_volume=.45, exterior_time=.25, exterior_lpf=520., exterior_lpf_time=.25, interior_volume=1., interior_time=.2)
    poner(o, ambient_zone_settings=z, priority=pr)
    sonido('A_BajoAgua', b, .8, .12, 'Agua')
    if mar:
        # El mar se termina: paredes invisibles dos metros antes del final.
        for cx, cy, lx, ly in ((x0 + 2, (y0 + y1) / 2, 1, y1 - y0), (x1 - 2, (y0 + y1) / 2, 1, y1 - y0), ((x0 + x1) / 2, y0 + 2, x1 - x0, 1), ((x0 + x1) / 2, y1 - 2, x1 - x0, 1)):
            a = crear(U.StaticMeshActor, P(cx, cy, (z0 + z1) / 2), nombre='Límite del mar', carpeta='Agua')
            a.static_mesh_component.set_static_mesh(EAL.load_asset('/Engine/BasicShapes/Cube'))
            a.set_actor_scale3d(U.Vector(lx, ly, z1 - z0 + 3))
            a.set_actor_hidden_in_game(True)
            a.static_mesh_component.set_visibility(False)
            a.static_mesh_component.set_collision_profile_name('InvisibleWall')
    log('agua', n, 'de %.1f m de hondo' % (z1 - z0))


# ---------------------------------------------------------------- sonido
def sonido(nombre, b, volumen=1., caida=5., carpeta='Sonido', bucle=True, etiquetas=(), apagado=False):
    """Ambiente que suena parejo dentro de la caja y se apaga «caida» metros más allá."""
    r = os.path.join(G['SRC'], 'Sonidos', nombre + '.wav')
    if os.path.exists(r):
        importar([r], G['C'] + '/Sonidos')
    w = cargar('Sonidos/' + nombre)
    if not w:
        log('FALTA el sonido', nombre)
        return None
    if w.get_editor_property('looping') != bucle:
        poner(w, looping=bucle)
        EAL.save_loaded_asset(w)
    if b is None:
        return w
    x0, x1, y0, y1, z0, z1 = b
    c = crear(U.AmbientSound, P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), nombre=nombre[2:], carpeta=carpeta, etiquetas=['sonido:' + nombre, *etiquetas]).get_component_by_class(U.AudioComponent)
    poner(c, sound=w, volume_multiplier=volumen, auto_activate=not apagado)
    s = c.get_editor_property('attenuation_overrides')
    if any(t.startswith('recorre') for t in etiquetas):         # lo que viene de lejos llega sin agudos
        poner(s, attenuate_with_lpf=True, lpf_radius_min=500., lpf_radius_max=caida * 100., lpf_frequency_at_min=20000., lpf_frequency_at_max=1100.)
    poner(s, attenuation_shape=U.AttenuationShape.BOX, attenuation_shape_extents=U.Vector((x1 - x0) * 50, (y1 - y0) * 50, (z1 - z0) * 50), falloff_distance=caida * 100.)
    poner(c, attenuation_overrides=s, override_attenuation=True)
    return w


def alcances():
    """Cómo se apagan los sonidos sueltos con la distancia: Suelto (45 m) y Lejos (160 m)."""
    for n, cerca, caida, corte in (('SA_Suelto', 2.5, 45., 1500.), ('SA_Lejos', 12., 160., 1400.)):
        a = cargar('Sonidos/' + n) or AT.create_asset(n, G['C'] + '/Sonidos', U.SoundAttenuation, U.SoundAttenuationFactory())
        s = a.get_editor_property('attenuation')
        poner(s, attenuation_shape=U.AttenuationShape.SPHERE, attenuation_shape_extents=U.Vector(cerca * 100, 0, 0), falloff_distance=caida * 100, distance_algorithm=U.AttenuationDistanceModel.NATURAL_SOUND,
              d_b_attenuation_at_max=-46., spatialize=True, attenuate_with_lpf=True, lpf_radius_min=cerca * 200, lpf_radius_max=caida * 100, lpf_frequency_at_min=20000., lpf_frequency_at_max=corte)
        a.set_editor_property('attenuation', s)
        EAL.save_loaded_asset(a)


def sueltos(nombres):
    """Importa sonidos que se tocan una vez, con todas sus variantes: «A_Perro» trae A_Perro_1, A_Perro_2…"""
    F = glob.glob(os.path.join(G['SRC'], 'Sonidos', 'A_*.wav'))
    for n in sorted(nombres):
        L = [f for f in F if os.path.basename(f)[:-4] == n or re.fullmatch(re.escape(n) + r'_\d+', os.path.basename(f)[:-4])]
        if not L:
            log('FALTA el sonido', n)
        for f in sorted(L):
            sonido(os.path.basename(f)[:-4], None, bucle=False)


# ---------------------------------------------------------------- jugador
def candil():
    """Las piezas del candil de mano (blender/candil.py deja Escenas/Candil.fbx y .json). El juego las cuelga de la cámara."""
    D = json.load(open(G['SRC'] + '/Escenas/Candil.json', encoding='utf-8'))
    M = G['C'] + '/Mallas/Candil'
    t = U.AssetImportTask()
    poner(t, filename=G['SRC'] + '/Escenas/Candil.fbx', destination_path=M, automated=True, replace_existing=True, save=True, options=opciones_fbx())
    AT.import_asset_tasks([t])
    leer_medias()
    for k, r in D['materiales'].items():
        material(k, r, 'Candil')
    pie = P(*next(p['pos'] for p in D['piezas'] if p['malla'] == 'MD_Llama'))
    canal = U.LightingChannels(channel0=False, channel1=True, channel2=False)
    for p in D['piezas']:
        n = p['malla'][3:]
        a = next((x for x in (EAL.load_asset(M + '/' + r) for r in ('Candil_' + p['malla'], p['malla']) if EAL.does_asset_exist(M + '/' + r)) if x), None)
        if not a:
            log('FALTA la malla', p['malla'])
            continue
        malla_lista(a, False)
        for i, s in enumerate(a.get_editor_property('static_materials')):
            a.set_material(i, cargar('Materiales/Candil/MI_' + str(s.get_editor_property('imported_material_slot_name'))))
        EAL.save_loaded_asset(a)
        b = eas().spawn_actor_from_object(a, U.Vector(0, 0, 120))
        b.set_actor_label('Candil ' + n)
        b.set_folder_path('Jugador')
        b.set_editor_property('tags', ['candil:cuerpo', 'pie:%.3f:%.3f:%.3f' % pie.to_tuple()] if n == 'Candil' else ['candil:' + n.lower()])
        c = b.static_mesh_component
        c.set_mobility(U.ComponentMobility.MOVABLE)
        c.set_collision_profile_name('NoCollision')
        # Se alumbra solo con su propia luz: a tres centímetros de la llama, la del mundo lo dejaría blanco.
        poner(c, cast_shadow=False, lighting_channels=canal, affect_dynamic_indirect_lighting=False, affect_distance_field_lighting=False)
    for n, radio, q in (('luz', 1400., {}), ('propia', 60., dict(lighting_channels=canal, cast_shadows=False, volumetric_scattering_intensity=0., indirect_lighting_intensity=0.))):
        a = crear(U.PointLight, U.Vector(0, 0, 120), nombre='Candil ' + n, carpeta='Jugador', etiquetas=['candil:' + n])
        c = a.get_component_by_class(U.PointLightComponent)
        c.set_mobility(U.ComponentMobility.MOVABLE)
        poner(c, **{**dict(intensity_units=U.LightUnits.LUMENS, intensity=0., attenuation_radius=radio, use_temperature=True, temperature=1950., source_radius=.7, soft_source_radius=1.5, cast_shadows=True,
                           volumetric_scattering_intensity=.8, specular_scale=.7), **q})
    sueltos(('A_Fosforo', 'A_Soplo', 'A_Siseo'))


def linterna():
    a = crear(U.SpotLight, U.Vector(0, 0, 120), nombre='Linterna', carpeta='Jugador', etiquetas=['linterna'])
    c = a.get_component_by_class(U.SpotLightComponent)
    c.set_mobility(U.ComponentMobility.MOVABLE)
    poner(c, intensity_units=U.LightUnits.LUMENS, intensity=0., attenuation_radius=2800., inner_cone_angle=6., outer_cone_angle=27., use_temperature=True, temperature=4700., source_radius=1.6, cast_shadows=True,
          volumetric_scattering_intensity=1.6, specular_scale=.6)
    c.set_visibility(False)
    sonido('A_Linterna', None, bucle=False)
    if not cargar('Texturas/T_Aviso'):
        return
    b = crear(U.StaticMeshActor, U.Vector(0, 0, 120), nombre='Aviso', carpeta='Jugador', etiquetas=['aviso'])
    c = b.static_mesh_component
    c.set_mobility(U.ComponentMobility.MOVABLE)
    c.set_static_mesh(EAL.load_asset('/Engine/BasicShapes/Plane'))
    c.set_material(0, maestro('M_Aviso'))
    c.set_collision_profile_name('NoCollision')
    b.set_actor_scale3d(U.Vector(.30, .30 * 192 / 1024, 1.))
    b.set_actor_hidden_in_game(True)
    poner(c, cast_shadow=False, affect_distance_field_lighting=False, affect_dynamic_indirect_lighting=False)


# ---------------------------------------------------------------- mapas
def abrir_vacio(mapa):
    """Abre el mapa y lo vacía, o lo crea. new_level sobre uno que ya existe falla sin avisar."""
    m = G['C'] + '/Mapas/' + mapa
    if EAL.does_asset_exist(m):
        les().load_level(m)
        w = U.get_editor_subsystem(U.UnrealEditorSubsystem).get_editor_world()
        for l in list(U.EditorLevelUtils.get_levels(w)):
            if not l.get_path_name().startswith(m + '.'):
                U.EditorLevelUtils.remove_level_from_world(l)
        for a in eas().get_all_level_actors():
            if not isinstance(a, U.WorldSettings):
                eas().destroy_actor(a)
    else:
        les().new_level(m)
    return m


def mapa_de_inicio(mapa):
    ini = os.path.join(os.path.dirname(J['proyecto']), 'Config', 'DefaultEngine.ini')
    t = open(ini, encoding='utf-8-sig').read()
    m = '%s/Mapas/%s.%s' % (G['C'], mapa, mapa)
    n = re.sub(r'(?m)^(EditorStartupMap|GameDefaultMap)=.*$', lambda q: q.group(1) + '=' + m, t)
    if n != t:
        open(ini, 'w', encoding='utf-8').write(n)
        log('mapa de inicio', mapa)

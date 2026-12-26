"""Importa el personaje sobre el esqueleto del maniquí y lo pone en lugar del robot de la plantilla, con sus animaciones de nado.
Si no hay SKM_Personaje.fbx, importa solo las animaciones (sirven igual con el maniquí).
  python sesion.py RUTA_DE_LA_SKILL/personaje/importar_personaje.py"""
import unreal,glob,os
import json
J=json.load(open(JUEGO_JSON,encoding='utf-8'));D=J['importar']+'/Personaje/';C=J['contenido']+'/Personaje';_R=open(REGISTRO,'w',encoding='utf-8')
def P(*a):_R.write(' '.join(str(q) for q in a)+'\n');_R.flush()
ea=unreal.EditorAssetLibrary;at=unreal.AssetToolsHelpers.get_asset_tools()
unreal.SystemLibrary.execute_console_command(None,'Interchange.FeatureFlags.Import.FBX False');ME='/Game/Characters/Mannequins/'
esq=unreal.load_asset(ME+'Meshes/SK_Mannequin');man=unreal.load_asset(ME+'Meshes/SKM_Manny_Simple')
def importa(f,n,op=None):
    t=unreal.AssetImportTask();t.filename=f;t.destination_path=C;t.destination_name=n;t.automated=True;t.replace_existing=True;t.save=True
    if op:t.options=op
    at.import_asset_tasks([t]);return unreal.load_asset(C+'/'+n)
def material(n,oculta=False):
    m=unreal.load_asset(C+'/'+n) if ea.does_asset_exist(C+'/'+n) else at.create_asset(n,C,unreal.Material,unreal.MaterialFactoryNew());e=unreal.MaterialEditingLibrary;e.delete_all_material_expressions(m)
    m.set_editor_property('two_sided',True)
    if oculta:
        m.set_editor_property('blend_mode',unreal.BlendMode.BLEND_MASKED);k=e.create_material_expression(m,unreal.MaterialExpressionConstant,-300,0);k.set_editor_property('r',0.);e.connect_material_property(k,'',unreal.MaterialProperty.MP_OPACITY_MASK)
    else:
        s=e.create_material_expression(m,unreal.MaterialExpressionTextureSample,-400,0);s.set_editor_property('texture',tex);e.connect_material_property(s,'RGB',unreal.MaterialProperty.MP_BASE_COLOR)
        for v,p,y in ((.72,unreal.MaterialProperty.MP_ROUGHNESS,300),(.35,unreal.MaterialProperty.MP_SPECULAR,400)):k=e.create_material_expression(m,unreal.MaterialExpressionConstant,-300,y);k.set_editor_property('r',v);e.connect_material_property(k,'',p)
    e.set_material_usage(m,unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH);ea.save_loaded_asset(m);return m
PROPIO=os.path.exists(D+'SKM_Personaje.fbx')
if PROPIO:tex=importa(D+'T_Personaje.png','T_Personaje');cu=material('M_Personaje');oc=material('M_Oculta',True)
def opciones(anim):
    ui=unreal.FbxImportUI();ui.automated_import_should_detect_type=False;ui.import_as_skeletal=True;ui.skeleton=esq;ui.import_materials=False;ui.import_textures=False;ui.create_physics_asset=False
    if anim:ui.mesh_type_to_import=ui.original_import_type=unreal.FBXImportType.FBXIT_ANIMATION;ui.import_mesh=False;ui.import_animations=True;ui.anim_sequence_import_data.set_editor_property('animation_length',unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    else:
        ui.mesh_type_to_import=ui.original_import_type=unreal.FBXImportType.FBXIT_SKELETAL_MESH;ui.import_mesh=True;ui.import_animations=False;q=ui.skeletal_mesh_import_data
        q.set_editor_property('update_skeleton_reference_pose',False);q.set_editor_property('normal_import_method',unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    return ui
if PROPIO:
    sm=importa(D+'SKM_Personaje.fbx','SKM_Personaje',opciones(False));P('malla',sm,sm.skeleton.get_name(),'ranuras',[str(m.material_slot_name) for m in sm.materials],'caja',sm.get_bounds().box_extent,sm.get_bounds().origin)
    ms=sm.materials;L=[]
    for m in ms:m.set_editor_property('material_interface',cu);L.append(m)
    sm.set_editor_property('materials',L)
    for k in ('physics_asset','post_process_anim_blueprint'):
        try:v=man.get_editor_property(k);sm.set_editor_property(k,v);P(k,v.get_name() if v else None)
        except Exception as e:P('sin',k,str(e)[:120])
    ea.save_loaded_asset(sm)
for f in sorted(glob.glob(D+'A_Nado_*.fbx')):
    n=os.path.basename(f)[:-4];a=importa(f,n,opciones(True))
    if a:P('animación',n,'%.3f s'%a.get_play_length(),a.get_editor_property('target_frame_rate') if hasattr(a,'target_frame_rate') else '');ea.save_loaded_asset(a)
    else:P('NO IMPORTÓ',n)
if PROPIO:
    bp=unreal.load_asset('/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter');sub=unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem);F=unreal.SubobjectDataBlueprintFunctionLibrary;v=set()
    for h in sub.k2_gather_subobject_data_for_blueprint(bp):
        o=F.get_object(F.get_data(h))
        if not o or o.get_name() in v:continue
        v.add(o.get_name())
        if isinstance(o,unreal.SkeletalMeshComponent):
            o.set_editor_property('skeletal_mesh_asset',sm);i=next((i for i,m in enumerate(L) if 'Cabeza' in str(m.material_slot_name)),1);l=[None]*len(L)
            if 'FirstPerson' in o.get_name():l[i]=oc
            o.set_editor_property('override_materials',l);P(o.get_name(),'->',o.skeletal_mesh_asset.get_name(),[m.get_name() if m else None for m in o.get_editor_property('override_materials')])
        elif isinstance(o,unreal.CameraComponent):P('cámara',o.get_editor_property('relative_location'),o.get_editor_property('relative_rotation'),'en',o.get_attach_socket_name())
    unreal.BlueprintEditorLibrary.compile_blueprint(bp);ea.save_loaded_asset(bp)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True);P('LISTO');_R.close()

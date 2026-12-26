"""Le pone a un personaje propio (Tripo, escaneo, Blender) el esqueleto del maniquí de Unreal, para que sirvan todas sus animaciones.
Lleva la malla desde la pose en que está (brazos a 45°, palmas al frente) a la pose de referencia del maniquí, con sus mismos ejes de hueso.
Hace falta en Importar/Personaje:
  malla.blend            un solo objeto de malla. Opcional: grupo de vértices «cara», que conserva más detalle al reducir triángulos.
  articulaciones.json    posición de cada articulación en esa malla (ver articulaciones.py)
  SKM_Manny_Simple.fbx   el maniquí (lo saca exportar_maniqui.py)
  T_Personaje.png        su textura
  blender -b --factory-startup -t 4 -P esqueleto.py -- 1.79      altura en metros
La malla de entrada mira a +X, con la izquierda del personaje en +Y y 1 unidad de alto (así sale de Tripo); si no, cambiar «gira»."""
import bpy,json,os,time
import numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scripts'));from comun import Juego;D=(Juego().dir_importar/'Personaje').as_posix()+'/'
ESC=float(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else 1.75;TRI=96000;t0=time.time()
bpy.ops.wm.open_mainfile(filepath=D+'malla.blend');o=next(o for o in bpy.data.objects if o.type=='MESH')
m=o.modifiers.new('d','DECIMATE');m.ratio=TRI/sum(len(p.vertices)-2 for p in o.data.polygons);m.use_collapse_triangulate=True;
if 'cara' in o.vertex_groups:m.vertex_group='cara';m.invert_vertex_group=True;m.vertex_group_factor=2.5
me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));mw=np.array(o.matrix_world);bpy.data.objects.remove(o)
[me.attributes.remove(q) for q in [q for q in me.attributes if q.name=='piel']];V=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',V);V=V.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]
gira=lambda a:np.stack([a[...,1],-a[...,0],a[...,2]],-1)*ESC   # mira a -Y, izquierda en +X, en metros
V=gira(V);J={k:gira(np.array(v)) for k,v in json.load(open(D+'articulaciones.json')).items()}
bpy.ops.import_scene.fbx(filepath=D+'SKM_Manny_Simple.fbx');ar=next(o for o in bpy.data.objects if o.type=='ARMATURE');mm=next(o for o in bpy.data.objects if o.type=='MESH')
A=ar.matrix_world.copy();B=[b for b in ar.data.bones];orden=[b.name for b in B];pad={b.name:b.parent.name if b.parent else None for b in B};MR={b.name:np.array((A@b.matrix_local).to_3x3().normalized()) for b in B};MJ={b.name:np.array(A@b.head_local) for b in B}
minr=lambda a,b:np.array(Vector(a).rotation_difference(Vector(b)).to_matrix());un=lambda v:v/np.linalg.norm(v);I=np.eye(3)
R={};Q={};E={}   # giro del maniquí al personaje, posición y escala de cada hueso
def marco(p,l):a=un(p['middle_01'+l]-p['hand'+l]);b=p['index_01'+l]-p['pinky_01'+l];b=un(b-a*(a@b));return np.stack([a,b,np.cross(a,b)],1)
sig={'upperarm':'lowerarm','lowerarm':'hand','thigh':'calf','calf':'foot'}
for f in ('thumb','index','middle','ring','pinky'):sig[f+'_01']=f+'_02';sig[f+'_02']=f+'_03'
for b in orden:
    p=pad[b];l=b[-2:] if b[-2:] in('_l','_r') else '';n=b[:-2] if l else b;Rp=R.get(p,I);Ep=E.get(p,1.)
    Q[b]=J[b] if b in J else (Q[p]+Rp@(MJ[b]-MJ[p])*Ep if p else MJ[b].copy())
    if n in sig:
        c=sig[n]+l;dm=MJ[c]-MJ[b];dc=J[c]-J[b];R[b]=minr(Rp@dm,dc)@Rp;E[b]=np.linalg.norm(dc)/np.linalg.norm(dm)
    elif n=='hand':R[b]=marco(J,l)@marco(MJ,l).T;E[b]=np.linalg.norm(J['middle_01'+l]-J[b])/np.linalg.norm(MJ['middle_01'+l]-MJ[b])
    elif n in('foot','ball'):   # el pie queda apoyado: solo gira de costado
        if n=='foot':
            a=MJ['ball'+l]-MJ[b];c=J['ball'+l]-J[b];a[2]=c[2]=0;R[b]=minr(a,c);E[b]=np.linalg.norm(c)/np.linalg.norm(a)
        else:R[b]=Rp;E[b]=Ep
    elif l and n[:-3] in ('thumb','index','middle','ring','pinky') and n.endswith('_03'):R[b]=Rp;E[b]=np.linalg.norm(J[n[:-3]+'_f'+l]-J[b])/(np.linalg.norm(MJ[b]-MJ[p])*(1.05 if 'thumb' in n else .95))
    elif 'twist' in n or 'metacarpal' in n:R[b]=Rp;E[b]=Ep
    else:R[b]=I;E[b]=1.
for l in '_l','_r':   # la muñeca gira media vuelta: se reparte por el antebrazo
    ej=Vector(un(J['hand'+l]-J['lowerarm'+l]));q=Matrix(R['hand'+l]@R['lowerarm'+l].T).to_quaternion();ang=2*np.arctan2(Vector((q.x,q.y,q.z)).dot(ej),q.w);ang=(ang+np.pi)%(2*np.pi)-np.pi;print('@ giro de muñeca%s %.0f grados'%(l,np.degrees(ang)))
    for tw,fr in (('lowerarm_twist_02',.33),('lowerarm_twist_01',.72)):R[tw+l]=np.array(Quaternion(ej,ang*fr).to_matrix())@R['lowerarm'+l]
# Pose de referencia nueva: ejes del maniquí con las medidas del personaje
N={}
for b in orden:p=pad[b];N[b]=N[p]+R[p].T@(Q[b]-Q[p]) if p else Q[b].copy()
for a,b in (('ik_foot_l','foot_l'),('ik_foot_r','foot_r'),('ik_hand_l','hand_l'),('ik_hand_r','hand_r'),('ik_hand_gun','hand_r')):
    if a in N:N[a]=N[b].copy()
# Pesos: el maniquí se acomoda a la pose del personaje y le presta los suyos
gn=[g.name for g in mm.vertex_groups];MV=np.array([mm.matrix_world@v.co for v in mm.data.vertices]);WM=np.zeros((len(MV),len(gn)))
for v in mm.data.vertices:
    for g in v.groups:WM[v.index,g.group]=g.weight
WM/=np.maximum(WM.sum(1,keepdims=True),1e-9);PM=np.zeros_like(MV)
for i,b in enumerate(gn):
    if b in Q:k=WM[:,i]>0;PM[k]+=WM[k,i,None]*((MV[k]-MJ[b])*E[b]@R[b].T+Q[b])
mm.data.calc_loop_triangles();T=np.array([t.vertices for t in mm.data.loop_triangles]);bv=BVHTree.FromPolygons(PM.tolist(),T.tolist());W=np.zeros((len(V),len(gn)));dist=np.zeros(len(V))
for i,v in enumerate(V):
    c,_,j,d=bv.find_nearest(v);a,b,e=PM[T[j]];v0,v1,v2=b-a,e-a,np.array(c)-a;d00,d01,d11,d20,d21=v0@v0,v0@v1,v1@v1,v2@v0,v2@v1;q=max(d00*d11-d01*d01,1e-14);y=(d11*d20-d01*d21)/q;z=(d00*d21-d01*d20)/q;w=np.clip([1-y-z,y,z],0,1);W[i]=(w/w.sum())@WM[T[j]];dist[i]=d
print('@ distancia al maniquí: media %.3f, máx %.3f m; %.0f s'%(dist.mean(),dist.max(),time.time()-t0))
ed=np.empty(len(me.edges)*2,int);me.edges.foreach_get('vertices',ed);ed=ed.reshape(-1,2);gr=np.bincount(ed.ravel(),minlength=len(V))[:,None]
dedo=np.array([any(k in g for k in('index','middle','ring','pinky','thumb')) for g in gn]);md=W[:,dedo].sum(1)
for it in range(14):
    s=np.zeros_like(W);np.add.at(s,ed[:,0],W[ed[:,1]]);np.add.at(s,ed[:,1],W[ed[:,0]]);f=np.where(md>.25,.5 if it<2 else 0,.5)[:,None];W=W*(1-f)+s/np.maximum(gr,1)*f
W[W<.01]=0;co=np.sort(W,1)[:,-8][:,None];W[W<co]=0;W/=W.sum(1,keepdims=True)
S=np.zeros_like(V);rn=np.zeros((len(V),3,3))
for i,b in enumerate(gn):
    if b in Q:k=W[:,i]>0;S[k]+=W[k,i,None]*((V[k]-Q[b])@R[b]+N[b])
suelo=np.percentile(S[S[:,2]<.05][:,2],1) if (S[:,2]<.05).any() else S[:,2].min();S[:,2]-=suelo
for b in orden:
    if b not in('root','ik_foot_root','ik_hand_root','interaction','center_of_mass'):N[b][2]-=suelo
print('@ piso corregido %.3f m; alto %.3f; ancho x %.2f..%.2f'%(suelo,S[:,2].max(),S[:,0].min(),S[:,0].max()));print('@ cadera %.3f cabeza %.3f mano'%(N['pelvis'][2],N['head'][2]),N['hand_l'].round(3),'(maniquí',MJ['hand_l'].round(3),')')
# Huesos nuevos
Ai=A.inverted();bpy.context.view_layer.objects.active=ar;ar.select_set(True);bpy.ops.object.mode_set(mode='EDIT');esc=A.to_scale()[0]
for eb in ar.data.edit_bones:eb.use_connect=False
for b in orden:
    eb=ar.data.edit_bones[b];L=eb.length;M=Matrix(MR[b]).to_4x4();M.translation=Vector(N[b]);G=Ai@M;G3=G.to_3x3().normalized().to_4x4();G3.translation=G.translation;eb.matrix=G3;eb.length=L
bpy.ops.object.mode_set(mode='OBJECT');err=max(np.abs(np.array((A@ar.data.bones[b].matrix_local).to_3x3().normalized())-MR[b]).max() for b in orden);print('@ ejes iguales al maniquí: error %.5f'%err)
# Malla nueva en lugar de la del maniquí
Li=np.array(mm.matrix_world.inverted());L=S@Li[:3,:3].T+Li[:3,3];me.vertices.foreach_set('co',L.ravel().astype('f'));me.shade_smooth();me.name='SKM_Personaje';mat=bpy.data.materials.new('M_Personaje');mat.use_nodes=True
im=mat.node_tree.nodes.new('ShaderNodeTexImage')
if os.path.exists(D+'T_Personaje.png'):im.image=bpy.data.images.load(D+'T_Personaje.png');mat.node_tree.links.new(im.outputs[0],next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'])
mc=mat.copy();mc.name='M_Cabeza';me.materials.clear();me.materials.append(mat);me.materials.append(mc)
cab=W[:,[i for i,g in enumerate(gn) if g in('head','neck_02')]].sum(1)   # la cabeza y el cuello de la campera van aparte: en primera persona se ocultan
cab=np.maximum(cab,(S[:,2]>.81*ESC)&(np.abs(S[:,0])<.073*ESC))
for q in me.polygons:q.material_index=int(cab[list(q.vertices)].mean()>.5)
ob=bpy.data.objects.new('SKM_Personaje',me);bpy.context.scene.collection.objects.link(ob);ob.parent=ar;ob.matrix_parent_inverse=mm.matrix_parent_inverse.copy();ob.matrix_basis=mm.matrix_basis.copy()
for i,g in enumerate(gn):
    vg=ob.vertex_groups.new(name=g)
    for w in np.unique(W[:,i].round(3)):
        if w>0:vg.add(np.nonzero(W[:,i].round(3)==w)[0].tolist(),float(w),'REPLACE')
md_=ob.modifiers.new('Armature','ARMATURE');md_.object=ar;bpy.data.objects.remove(mm);me.update()
bpy.ops.wm.save_as_mainfile(filepath=D+'personaje.blend');bpy.ops.object.select_all(action='DESELECT');ar.select_set(True);ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=D+'SKM_Personaje.fbx',use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=False,mesh_smooth_type='FACE',use_armature_deform_only=False,path_mode='STRIP');print('@ exportado %d triángulos, %d huesos, %.0f s'%(len(me.polygons),len(orden),time.time()-t0))

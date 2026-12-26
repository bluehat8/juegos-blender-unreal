"""Animaciones de nado para el esqueleto del maniquí de Unreal, hechas con las fases reales de cada estilo. Salen como FBX.
  Braza: tracción de brazos (0,08–0,38 del ciclo), recobro bajo el mentón, patada de rana (0,56–0,76) y deslizamiento.
  Crol: brazos alternados con codo alto, rolido del cuerpo de 32° y seis patadas por ciclo.
  Flota: remada de manos por delante del pecho y patada batidora de waterpolo.
La cabeza no se mueve de su lugar de pie: así la cámara y la física del juego (juego_nado.py) no cambian.
Usa Importar/Personaje/personaje.blend si hay un personaje propio (esqueleto.py) y, si no, el maniquí SKM_Manny_Simple.fbx (exportar_maniqui.py).
  blender -b --factory-startup -P nado.py              escribe A_Nado_Braza, A_Nado_Crol y A_Nado_Flota
  blender -b --factory-startup -P nado.py -- vista.png  solo dibuja las fases, para revisarlas antes"""
import bpy,sys,math
import numpy as np
from mathutils import Matrix,Vector,Quaternion
import sys;from pathlib import Path;sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'scripts'));from comun import Juego;D=(Juego().dir_importar/'Personaje').as_posix()+'/'
if Path(D+'personaje.blend').exists():bpy.ops.wm.open_mainfile(filepath=D+'personaje.blend')
else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.fbx(filepath=D+'SKM_Manny_Simple.fbx')
s=bpy.context.scene
ar=next(o for o in bpy.data.objects if o.type=='ARMATURE');A=ar.matrix_world.copy();Ai=A.inverted();B=[b.name for b in ar.data.bones];pad={b.name:b.parent.name if b.parent else None for b in ar.data.bones}
Rr={b.name:np.array((A@b.matrix_local).to_3x3().normalized()) for b in ar.data.bones};N={b.name:np.array(A@b.head_local) for b in ar.data.bones}
un=lambda v:np.asarray(v,float)/max(np.linalg.norm(v),1e-9);I=np.eye(3)
def rot(e,g):return np.array(Matrix.Rotation(math.radians(g),3,Vector(e)))
Rx=lambda g:rot((1,0,0),g);Rz=lambda g:rot((0,0,1),g)
def mez(a,b,t):return np.array(Matrix(a).to_quaternion().slerp(Matrix(b).to_quaternion(),t).to_matrix())
minr=lambda a,b:np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())
def marco(d,n):d=un(d);n=un(np.asarray(n)-d*(d@np.asarray(n)));return np.stack([d,n,np.cross(d,n)],1)
def curva(K):
    # Curva cerrada que respeta las pausas: pendientes monótonas entre claves
    t=np.array([k[0] for k in K]);v=np.array([np.concatenate([np.atleast_1d(np.asarray(q,float)) for q in k[1:]]) for k in K]);t=np.r_[t[-1]-1,t,t[0]+1];v=np.r_[v[-1:],v,v[:1]];h=np.diff(t);d=np.diff(v,axis=0)/h[:,None];m=np.zeros_like(v)
    for i in range(1,len(t)-1):a,b=d[i-1],d[i];w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1];ok=a*b>0;m[i]=np.where(ok,(w1+w2)/np.where(ok,w1/np.where(ok,a,1)+w2/np.where(ok,b,1),1),0)
    m[0]=m[-2];m[-1]=m[1]
    def f(x):
        x=x%1.;x=x if x>=t[0] else x+1;i=int(np.clip(np.searchsorted(t,x,'right')-1,0,len(h)-1));u=(x-t[i])/h[i];return (2*u**3-3*u*u+1)*v[i]+(u**3-2*u*u+u)*h[i]*m[i]+(3*u*u-2*u**3)*v[i+1]+(u**3-u*u)*h[i]*m[i+1]
    return f
# Medidas
lado=(('_l',1),('_r',-1));lb=[np.linalg.norm(N['lowerarm_l']-N['upperarm_l']),np.linalg.norm(N['hand_l']-N['lowerarm_l'])];lp=[np.linalg.norm(N['calf_l']-N['thigh_l']),np.linalg.norm(N['foot_l']-N['calf_l'])];LB,LP=sum(lb),sum(lp)
def ik(a,b,l,p):
    e=b-a;d=np.linalg.norm(e);e/=d;d=min(d,sum(l)*.997);p=un(p-e*(p@e));x=(d*d+l[0]**2-l[1]**2)/(2*d);h=math.sqrt(max(l[0]**2-x*x,0));q=a+e*x+p*h;return q,a+e*d,np.cross(p,e)
def pose(cad,pecho,cabeza,brazo,pierna):
    """cad, pecho y cabeza: giros. brazo(l) -> muñeca, codo, dedos, palma; pierna(l) -> tobillo, rodilla, punta, abertura. En ejes del pecho o la cadera: (afuera, adelante, arriba)."""
    X={b:I for b in B if not pad[b]};P={b:N[b].copy() for b in B if not pad[b]};X['pelvis']=cad;eje=lambda R,sg,v:R@np.array([sg*v[0],-v[1],v[2]])
    fijo={'spine_01':mez(cad,pecho,.2),'spine_02':mez(cad,pecho,.45),'spine_03':mez(cad,pecho,.7),'spine_04':pecho,'spine_05':pecho,'neck_01':mez(pecho,cabeza,.4),'neck_02':mez(pecho,cabeza,.75),'head':cabeza};HH={}
    for l,sg in lado:
        w,cod,ded,pal=brazo(l);el=max(0.,w[2])*20-max(0.,-w[2])*2;fijo['clavicle'+l]=pecho@rot((0,1,0),-sg*el)@rot((0,0,1),-sg*8*max(0.,w[1]));HH[l]=(w,cod,ded,pal)
    for b in B:
        p=pad[b]
        if not p:continue
        l=b[-2:] if b[-2:] in('_l','_r') else '';n=b[:-2] if l else b;sg=1 if l=='_l' else -1
        if b!='pelvis':P[b]=P[p]+X[p]@(N[b]-N[p])
        if b in fijo:X[b]=fijo[b]
        elif n=='upperarm':
            w,cod,ded,pal=HH[l];c,m,no=ik(P[b],P[b]+eje(pecho,sg,w)*LB,lb,eje(pecho,sg,cod));u0,l0=N['lowerarm'+l]-N[b],N['hand'+l]-N['lowerarm'+l];n0=np.cross(u0,l0);X[b]=marco(c-P[b],no)@marco(u0,n0).T;X['lowerarm'+l]=marco(m-c,no)@marco(l0,n0).T
            a0=un(N['middle_01'+l]-N['hand'+l]);b0=N['index_01'+l]-N['pinky_01'+l];b0=un(b0-a0*(a0@b0));c0=np.cross(a0,b0);d=un(eje(pecho,sg,ded));q=eje(pecho,sg,pal);q=un(q-d*(d@q));X['hand'+l]=np.stack([d,np.cross(sg*q,d),sg*q],1)@np.stack([a0,b0,c0],1).T
            e=un(m-c);q_=Matrix(X['hand'+l]@X['lowerarm'+l].T).to_quaternion();g=2*math.atan2(Vector((q_.x,q_.y,q_.z)).dot(Vector(e)),q_.w);g=(g+math.pi)%(2*math.pi)-math.pi
            for tw,fr in(('lowerarm_twist_02',.33),('lowerarm_twist_01',.72)):X[tw+l]=np.array(Quaternion(Vector(e),g*fr).to_matrix())@X['lowerarm'+l]
            sw=minr(X['clavicle'+l]@u0,c-P[b])@X['clavicle'+l];q_=Matrix(sw@X[b].T).to_quaternion();e=un(c-P[b]);g=2*math.atan2(Vector((q_.x,q_.y,q_.z)).dot(Vector(e)),q_.w);g=(g+math.pi)%(2*math.pi)-math.pi;ds={t:np.linalg.norm(N[t+l]-N[b])/lb[0] for t in('upperarm_twist_01','upperarm_twist_02')}
            for t,z in ds.items():X[t+l]=np.array(Quaternion(Vector(e),g*max(0.,.8-z)).to_matrix())@X[b]
            HH[l]=(d,q)
        elif n=='thigh':
            t,ro,pu,ab=pierna(l);c,m,no=ik(P[b],P[b]+eje(cad,sg,t)*LP,lp,eje(cad,sg,ro));u0,l0=N['calf'+l]-N[b],N['foot'+l]-N['calf'+l];X[b]=marco(c-P[b],no)@marco(u0,(1,0,0)).T;X['calf'+l]=marco(m-c,no)@marco(l0,(1,0,0)).T;X['foot'+l]=X['calf'+l]@Rz(sg*ab)@Rx(pu);X['ball'+l]=X['foot'+l]@Rx(max(0,pu)*.15)
        elif l and n[:-3] in('index','middle','ring','pinky') and n[-3:] in('_01','_02','_03'):
            f=n[:-3];i=int(n[-1]);d,q=HH[l];k={'index':0,'middle':1,'ring':2,'pinky':3}[f];g=(7,17,24)[i-1]+k*2;lat=np.cross(q,d)*sg;d2=un(d+lat*(.07,.0,-.05,-.11)[k]);d3=d2*math.cos(math.radians(g))+q*math.sin(math.radians(g))
            nx={1:'_02',2:'_03'}.get(i);r0=N[f+nx+l]-N[b] if nx else N[b]-N[p];X[b]=minr(X[p if i>1 else 'hand'+l]@r0,d3)@X[p if i>1 else 'hand'+l]
        elif b not in X:X[b]=X[p]
    # Todo el cuerpo cuelga de la cabeza, que queda quieta
    dz=N['head']-P['head']
    for b in B:
        if b=='pelvis' or pad[b] and not pad[b].startswith('ik_'):P[b]=P[b]+dz
    for a,b in(('ik_foot_l','foot_l'),('ik_foot_r','foot_r'),('ik_hand_l','hand_l'),('ik_hand_r','hand_r'),('ik_hand_gun','hand_r')):
        if a in B:P[a]=P[b];X[a]=X[b]@Rr[b]@Rr[a].T
    return X,P
R0=lambda v,*n:np.split(v,np.cumsum(n)[:-1])
EXT=((-.20,.17,.955),(1,.55,-.1),(.02,-.08,1),(.12,1,.08))
bB=curva([(0,*EXT),(.11,(.12,.20,.91),(1,.2,0),(.22,.02,.95),(.55,.8,0)),(.22,(.55,.32,.55),(.8,-.5,.5),(.25,.85,.35),(.1,.2,-1)),(.32,(.22,.62,.12),(.9,-.4,.3),(-.35,.9,.15),(-.7,0,-.7)),(.41,(-.25,.52,.22),(.7,.2,-.7),(-.25,.5,.8),(-.7,.5,-.3)),(.52,(-.24,.32,.68),(.9,.3,-.4),(-.02,.0,1),(-.1,1,0)),(.62,*EXT)])
JUN=((-.03,-.02,-.994),(.15,1,0),55,0)
pB=curva([(0,*JUN),(.34,*JUN),(.46,(.06,-.22,-.62),(.45,1,0),20,8),(.54,(.20,-.26,-.42),(.7,.8,0),-10,35),(.60,(.42,-.16,-.55),(.8,.6,0),-20,50),(.67,(.36,-.06,-.82),(.6,.8,0),12,28),(.76,*JUN)])
tB=curva([(0,8),(.2,13),(.40,27),(.55,14),(.68,8)])   # el pecho sube al cerrar la tracción y se estira en el deslizamiento
def braza(f):
    t=tB(f)[0];return pose(Rx(90-9-t*.25),Rx(90-t),Rx(6),lambda l:R0(bB(f),3,3,3,3),lambda l:[q if len(q)>1 else q[0] for q in R0(pB(f),3,3,1,1)])
bC=curva([(0,(-.08,.17,.95),(.9,.1,0),(0,-.03,1),(0,1,.03)),(.14,(-.08,.24,.94),(.9,-.2,.1),(0,.05,1),(0,1,-.05)),(.26,(.05,.55,.70),(.8,-.35,.6),(0,.85,.45),(0,.35,-.95)),(.40,(-.05,.80,.12),(.85,-.2,.5),(-.1,1,0),(0,0,-1)),(.52,(.02,.45,-.62),(.8,-.6,0),(0,.75,-.6),(0,-.5,-.85)),(.60,(.12,.05,-.90),(.6,-.9,0),(0,.2,-1),(-.6,-.5,-.3)),(.72,(.42,-.30,-.25),(.5,-1,.1),(.1,.4,-.8),(-.3,-.4,-.7)),(.86,(.35,-.15,.55),(.7,-.9,.2),(-.1,.5,.7),(-.1,.8,-.5))])
def crol(f):
    ro=32*math.cos(2*math.pi*(f-.73))
    def pi_(l):
        a=2*math.pi*(3*f+(0 if l=='_l' else .5));g=math.radians(13*math.sin(a));k=.022+.030*max(0.,math.sin(a+1.2));return (.02,math.sin(g)-k*1.2,-math.cos(g)+k),(.1,1,0),50-12*math.sin(a+.8),-6
    return pose(Rx(83)@Rz(ro*.55),Rx(80)@Rz(ro),Rx(10)@Rz(ro*.12),lambda l:R0(bC(f+(0 if l=='_l' else .5)),3,3,3,3),pi_)
def flota(f):
    def br(l):a=2*math.pi*2*f;v=math.cos(a);return (.40+.30*math.sin(a),.68,-.26+.05*math.cos(2*a)),(.8,-.2,-.7),(.12+.25*math.sin(a),1,.05),(.5*v,.15,-1)
    def pi_(l):a=2*math.pi*(2*f+(0 if l=='_l' else .5))*(1);return (.28+.15*math.cos(a),.14+.15*math.sin(a),-.76+.09*math.cos(a+1)),(.6,1,.1),8+16*math.sin(a),18+14*math.cos(a)
    b=1.5*math.sin(2*math.pi*f);return pose(Rx(9)@Rz(b),Rx(13)@Rz(-b),Rx(3),br,pi_)
CLIPS=dict(A_Nado_Braza=(braza,40),A_Nado_Crol=(crol,36),A_Nado_Flota=(flota,60));s.render.fps=30
rl={b.name:((b.parent.matrix_local.inverted()@b.matrix_local) if b.parent else b.matrix_local.copy()) for b in ar.data.bones}
def aplica(X,P,k=None):
    G={}
    for b in B:
        M=Matrix(X[b]@Rr[b]).to_4x4();M.translation=Vector(P[b]);g=Ai@M;q=g.to_3x3().normalized().to_4x4();q.translation=g.translation;G[b]=q;p=pad[b];pb=ar.pose.bones[b];pb.rotation_mode='QUATERNION';m=rl[b].inverted()@((G[p].inverted()@q) if p else q);an=pb.rotation_quaternion.copy();pb.matrix_basis=m
        if an.dot(pb.rotation_quaternion)<0:pb.rotation_quaternion.negate()
        if k is not None:pb.keyframe_insert('rotation_quaternion',frame=k);pb.keyframe_insert('location',frame=k)
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];ob=next(o for o in bpy.data.objects if o.type=='MESH')
if arg:exec(compile(open(__file__.replace('nado.py','nado_vista.py'),encoding='utf-8').read(),'vista','exec'))
else:
    for n,(fn,fr) in CLIPS.items():
        ar.animation_data_clear();ar.animation_data_create();ar.animation_data.action=bpy.data.actions.new(n);v=0;ant=None
        for k in range(fr+1):
            X,P=fn((k%fr)/fr);aplica(X,P,k)
            if ant:v=max(v,max(np.linalg.norm(P[b]-ant[b]) for b in('hand_l','hand_r','foot_l','foot_r'))*30)
            ant=P
        s.frame_start=0;s.frame_end=fr;bpy.ops.object.select_all(action='DESELECT');ar.select_set(True);bpy.context.view_layer.objects.active=ar
        bpy.ops.export_scene.fbx(filepath=D+n+'.fbx',use_selection=True,object_types={'ARMATURE'},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_bones=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,bake_anim_force_startend_keying=True,bake_anim_simplify_factor=0.);print('@',n,'%.2f s'%(fr/30),'extremidad más rápida %.1f m/s'%v)

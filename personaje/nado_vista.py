# Hoja de control de nado.py: cada estilo de costado y desde los ojos.
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=5;s.cycles.use_denoising=True;s.view_settings.view_transform='Standard';w=bpy.data.worlds.new('w');w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.62,.8,.86,1);w.node_tree.nodes['Background'].inputs[1].default_value=.9;s.world=w
l=bpy.data.lights.new('l','SUN');l.energy=1.8;L=bpy.data.objects.new('l',l);L.rotation_euler=(.5,.3,0);s.collection.objects.link(L);c=bpy.data.cameras.new('c');C=bpy.data.objects.new('c',c);s.collection.objects.link(C);s.camera=C;c.clip_start=.02
import os,tempfile
def foto(ojo,mira,orto,rx,ry):
    c.type='ORTHO' if orto else 'PERSP';C.location=ojo
    if orto:c.ortho_scale=orto
    else:c.angle=math.radians(90)
    C.rotation_euler=(Vector(mira)-Vector(ojo)).to_track_quat('-Z','Y').to_euler();s.render.resolution_x=rx;s.render.resolution_y=ry;t=os.path.join(tempfile.gettempdir(),'nado_t.png');s.render.filepath=t;bpy.ops.render.render(write_still=True);i=bpy.data.images.load(t,check_existing=False);a=np.empty(rx*ry*4,'f');i.pixels.foreach_get(a);bpy.data.images.remove(i);return a.reshape(ry,rx,4)[::-1,:,:3]
tr=bpy.data.materials.new('oculta');tr.use_nodes=True;tr.node_tree.nodes.clear();x_=tr.node_tree.nodes.new('ShaderNodeBsdfTransparent');tr.node_tree.links.new(x_.outputs[0],tr.node_tree.nodes.new('ShaderNodeOutputMaterial').inputs[0]);cabeza=ob.data.materials[1]
F=[];cual=arg[1].split(',') if len(arg)>1 else ['A_Nado_Braza','A_Nado_Crol','A_Nado_Flota'];H=N['head']
for n in cual:
    fn,_=CLIPS[n];ob.data.materials[1]=cabeza;fs=[0,.2,.32,.44,.56,.68] if 'Braza' in n else [0,.16,.33,.5,.66,.83] if 'Crol' in n else [0,.125,.25,.375,.5,.75];cen=(0,.45,1.45) if 'Flota' not in n else (0,-.05,1.05);fila=[]
    for f in fs:X,P=fn(f);aplica(X,P);bpy.context.view_layer.update();fila.append(foto((5,cen[1]-1.8,cen[2]+.9),cen,2.35 if 'Flota' not in n else 2.0,320,220))
    F.append(np.concatenate(fila,1));fila=[];ob.data.materials[1]=tr
    for f in fs:   # desde los ojos, sin la cabeza
        X,P=fn(f);aplica(X,P);bpy.context.view_layer.update();e=H+np.array([0,-.059,.028]);fila.append(foto(tuple(e),tuple(e+np.array([0,-1,-.12 if 'Flota' not in n else -.55])),0,320,180))
    F.append(np.concatenate(fila,1))
im=np.concatenate(F,0);h,w_=im.shape[:2];i=bpy.data.images.new('v',w_,h);i.pixels.foreach_set(np.concatenate([im[::-1],np.ones((h,w_,1),'f')],2).ravel().astype('f'));i.filepath_raw=arg[0];i.file_format='PNG';i.save()

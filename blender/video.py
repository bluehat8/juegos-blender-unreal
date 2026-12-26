"""Junta una carpeta de cuadros en un MP4, sin sonido:  blender -b --factory-startup -P video.py -- carpeta salida.mp4 30"""
import bpy,sys,os
d,sal,fps=sys.argv[sys.argv.index('--')+1:][:3]
F=sorted(f for f in os.listdir(d) if f.lower().endswith(('.png','.bmp','.jpg')))
s=bpy.context.scene
im=bpy.data.images.load(os.path.join(d,F[0]));W,H=im.size
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=W,H,100
s.render.fps=int(fps);s.frame_start,s.frame_end=1,len(F)
s.view_settings.view_transform='Standard'
e=s.sequence_editor_create();S=e.strips if hasattr(e,'strips') else e.sequences
q=S.new_image('v',os.path.join(d,F[0]),1,1)
for f in F[1:]:q.elements.append(f)
r=s.render
try:r.image_settings.media_type='VIDEO'
except Exception:pass
r.image_settings.file_format='FFMPEG'
r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264';r.ffmpeg.constant_rate_factor='MEDIUM';r.ffmpeg.audio_codec='NONE'
r.filepath=sal;r.use_sequencer=True;r.use_file_extension=False
bpy.ops.render.render(animation=True)
print('@video',W,H,len(F),os.path.getsize(sal)//1024,'KB')

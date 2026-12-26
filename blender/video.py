"""Junta una carpeta de cuadros en un MP4 (con sonido si se le da un .wav):  blender -b --factory-startup -P video.py -- carpeta salida.mp4 30 [sonido.wav]"""
import bpy,sys,os
A=sys.argv[sys.argv.index('--')+1:];d,sal,fps=A[:3];wav=A[3] if len(A)>3 else None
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
if wav:                        # el juego suena bajo a propósito; en un video suelto se sube hasta casi el tope, todo por igual
    import wave,numpy as np
    w=wave.open(wav);x=np.abs(np.frombuffer(w.readframes(w.getnframes()),'<i2')/32768.).max()
    k=S.new_sound('a',wav,2,1);k.volume=min(8.,.8/max(x,1e-3));print('@sonido subido x%.1f'%k.volume)
try:r.image_settings.media_type='VIDEO'
except Exception:pass
r.image_settings.file_format='FFMPEG'
r.ffmpeg.format='MPEG4';r.ffmpeg.codec='H264';r.ffmpeg.constant_rate_factor='MEDIUM';r.ffmpeg.audio_codec='AAC' if wav else 'NONE'
r.filepath=sal;r.use_sequencer=True;r.use_file_extension=False
bpy.ops.render.render(animation=True)
print('@video',W,H,len(F),os.path.getsize(sal)//1024,'KB')

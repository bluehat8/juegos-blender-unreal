"""Crea un proyecto de Unreal en primera persona listo para usar con estas herramientas, sin pasar por el lanzador.
  python nuevo_proyecto.py MiLeyenda --carpeta D:/MiLeyenda [--fuentes carpeta] [--motor "C:/.../UE_5.9"] [--blender ".../blender.exe"]
Deja el proyecto en <carpeta>/MiLeyenda, la carpeta de intercambio en <carpeta>/Importar y juego.json en --fuentes
(por defecto, la carpeta actual: donde se guarden los .blend y los scripts del juego).
"""
import argparse
import json
import re
import shutil
import sys
import uuid
from pathlib import Path
from comun import DEFECTO, SKILL

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument('nombre')
a.add_argument('--carpeta', required=True)
a.add_argument('--fuentes', default='.')
a.add_argument('--motor')
a.add_argument('--blender')
a = a.parse_args()
if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{1,19}', a.nombre):
    sys.exit('El nombre va sin espacios ni acentos y con 20 letras como máximo (regla de Unreal).')


def ultimo(raices, patron):
    v = [p for r in raices for p in Path(r).glob(patron)]
    return max(v, key=lambda p: [int(n) for n in re.findall(r'\d+', p.name if p.is_dir() else p.parent.name)] or [0], default=None)


motor = Path(a.motor) if a.motor else ultimo([Path.home() / 'Epic Games', 'C:/Program Files/Epic Games', 'D:/Epic Games'], 'UE_*')
blender = Path(a.blender) if a.blender else ultimo(['C:/Program Files/Blender Foundation'], '*/blender.exe')
if not motor or not (motor / 'Templates/TP_FirstPersonBP').exists():
    sys.exit('No encontré Unreal con su plantilla en primera persona. Pasá --motor.')
carpeta, fuentes = Path(a.carpeta).resolve(), Path(a.fuentes).resolve()
if 'onedrive' in str(carpeta).lower():
    sys.exit('No va en OneDrive: Unreal escribe miles de archivos y la sincronización los traba. Elegí otra carpeta.')
P = carpeta / a.nombre
if P.exists():
    sys.exit('%s ya existe: no lo piso.' % P)
if (fuentes / 'juego.json').exists():
    sys.exit('%s ya tiene un juego.json: no lo piso.' % fuentes)
libre = shutil.disk_usage(carpeta.anchor).free / 1e9
if libre < 25:
    sys.exit('Quedan %.0f GB en %s; un proyecto con Lumen y escaneos pide unos 25 como mínimo.' % (libre, carpeta.anchor))

T = motor / 'Templates'
shutil.copytree(T / 'TP_FirstPersonBP' / 'Content', P / 'Content')
shutil.copytree(T / 'TP_FirstPersonBP' / 'Config', P / 'Config', ignore=shutil.ignore_patterns('TemplateDefs.ini', 'config.ini'))
for paquete in ('Characters', 'LevelPrototyping', 'Input'):
    shutil.copytree(T / 'TemplateResources/High' / paquete / 'Content', P / 'Content' / paquete)
for f in (P / 'Config').glob('*.ini'):
    f.write_text(f.read_text('utf-8-sig').replace('TP_FirstPersonBP', a.nombre), 'utf-8')
g = P / 'Config/DefaultGame.ini'
g.write_text(re.sub(r'ProjectID=\w+', 'ProjectID=' + uuid.uuid4().hex.upper(), g.read_text('utf-8')).replace('First Person BP Game Template', a.nombre), 'utf-8')
e = P / 'Config/DefaultEngine.ini'
t = e.read_text('utf-8').replace('r.Shadow.Virtual.Enable=1', '''r.Shadow.Virtual.Enable=1
r.SkinCache.CompileShaders=True
r.Substrate=True
r.Substrate.ProjectGBufferFormat=0
r.DefaultFeature.LocalExposure.HighlightContrastScale=0.8
r.DefaultFeature.LocalExposure.ShadowContrastScale=0.8''')
t += '''
[/Script/HardwareTargeting.HardwareTargetingSettings]
TargetedHardwareClass=Desktop
AppliedTargetedHardwareClass=Desktop
DefaultGraphicsPerformance=Maximum
AppliedDefaultGraphicsPerformance=Maximum

[/Script/PythonScriptPlugin.PythonScriptPluginSettings]
bRemoteExecution=True

; Límites de calor: tope de cuadros y núcleos libres mientras se compilan los sombreadores.
[SystemSettings]
t.MaxFPS=30
r.VSyncEditor=1

[DevOptions.Shaders]
NumUnusedShaderCompilingThreads=4
NumUnusedShaderCompilingThreadsDuringGame=6
'''
e.write_text(t, 'utf-8')
u = json.loads((T / 'TP_FirstPersonBP/TP_FirstPersonBP.uproject').read_text('utf-8-sig'))
u['EngineAssociation'] = motor.name.replace('UE_', '')
u['Plugins'] += [dict(Name=n, Enabled=True) for n in ('PythonScriptPlugin', 'EditorScriptingUtilities')]
(P / (a.nombre + '.uproject')).write_text(json.dumps(u, indent=1), 'utf-8')
s = P / 'Saved/Config/WindowsEditor'
s.mkdir(parents=True)
(s / 'GameUserSettings.ini').write_text('''[/Script/Engine.GameUserSettings]
bUseVSync=True
ResolutionSizeX=1280
ResolutionSizeY=720
FullscreenMode=1
Version=5
FrameRateLimit=30.000000

[ScalabilityGroups]
sg.ResolutionQuality=85
''' + ''.join('sg.%sQuality=2\n' % k for k in ('ViewDistance', 'AntiAliasing', 'Shadow', 'GlobalIllumination', 'Reflection', 'PostProcess', 'Texture', 'Foliage', 'Shading', 'Landscape')) + 'sg.EffectsQuality=1\n', 'utf-8')
shutil.copytree(SKILL / 'juego', P / 'Content/Python')
(P / 'Content/Python/juego_datos.json').write_text(json.dumps(dict(contenido='/Game/' + a.nombre, paso=DEFECTO['paso'], apuro=DEFECTO['apuro'], mapas={}), indent=1), 'utf-8')
for d in ('Escenas', 'Texturas', 'Sonidos', 'registros'):
    (carpeta / 'Importar' / d).mkdir(parents=True, exist_ok=True)
fuentes.mkdir(parents=True, exist_ok=True)
(fuentes / 'juego.json').write_text(json.dumps(dict(
    nombre=a.nombre, motor=motor.as_posix(), blender=blender.as_posix() if blender else '', proyecto=(P / (a.nombre + '.uproject')).as_posix(),
    importar=(carpeta / 'Importar').as_posix(), contenido='/Game/' + a.nombre, **DEFECTO), indent=1, ensure_ascii=False), 'utf-8')
print('Proyecto  %s\nMotor     %s\nBlender   %s\nJuego     %s\nLa primera vez que se abra, Unreal compila sombreadores varios minutos: es normal.\nSigue, desde la carpeta de juego.json: texturas_base.py y sonidos_base.py (sin eso, los materiales y los ambientes avisan que faltan archivos). Los ejemplos usan los escaneos Yeso, Piedra y Madera: ver recursos_y_licencias.md; sin ellos sale color con manchas y grietas.' % (P, motor, blender or 'NO ENCONTRADO: completalo en juego.json', fuentes / 'juego.json'))

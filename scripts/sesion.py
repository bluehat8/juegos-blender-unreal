"""Abre Unreal una sola vez, corre los pasos en orden, guarda y lo cierra. Muestra la temperatura máxima.
Mantener el editor abierto calienta el equipo: por eso todo lo que necesita el editor pasa por acá.

  python sesion.py importar:Laguna                  importa la escena entera (texturas, mallas, materiales y mapa)
  python sesion.py importar:Laguna:materiales+mapa  solo esos pasos
  python sesion.py importar:Casa importar:Laguna unir caminar:Recorrido
  python sesion.py caminar:Laguna                   a qué lugares se llega a pie desde el inicio
  python sesion.py choque                           rehace el choque exacto de todas las mallas
  python sesion.py ruta/a/mi_script.py              cualquier script propio (tiene que escribir su registro y terminar en LISTO)
"""
import sys
import time
from comun import SKILL, Juego, Termometro, Unreal, exigir_cerrado, lanzar_editor

if len(sys.argv) < 2:
    sys.exit(__doc__)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
j = Juego()
exigir_cerrado()
t0 = time.time()
p = lanzar_editor(j)
gpu = Termometro(j.gpu_max, p)
gpu.start()
u = Unreal(j)
bien = True
try:
    u.conectar(900, p)
    while p.poll() is None and 'LIBRE' not in u.corre("import unreal\nprint('LIBRE' if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world() else '')")[1]:
        time.sleep(3)
    print('editor listo, %.0f s' % (time.time() - t0), flush=True)
    for paso in sys.argv[1:]:
        t1, partes = time.time(), paso.split(':')
        propio = paso.endswith('.py')
        nombre = 'importar_escena' if partes[0] == 'importar' else 'propio' if propio else {'unir': 'unir_mapas', 'choque': 'choque_exacto'}.get(partes[0], partes[0])
        archivo = paso if propio else SKILL / 'unreal' / (nombre + '.py')
        reg = j.registros / (nombre + '.log')
        reg.unlink(missing_ok=True)      # un registro viejo se confunde con el de ahora
        v = dict(ESCENA=partes[1], PASOS=partes[2] if len(partes) > 2 else 'todo') if partes[0] in ('importar', 'caminar') else {}
        ok, texto = u.archivo(archivo, REGISTRO=reg.as_posix(), SKILL=SKILL.as_posix(), **v)
        l = reg.read_text('utf-8').rstrip() if reg.exists() else texto.rstrip()
        print('--- %s (%.0f s)\n%s' % (paso, time.time() - t1, l), flush=True)
        if not ok or (reg.exists() and not l.endswith('LISTO')):
            bien = False
            print('ATENCIÓN: «%s» no terminó. No sigo con los demás pasos, para no trabajar sobre algo a medio armar.' % paso)
            if texto.strip():
                print(texto.strip()[-1500:])
            break
    if p.poll() is None:
        u.corre("import unreal\nunreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)\nunreal.SystemLibrary.execute_console_command(None,'QUIT_EDITOR')")
finally:
    u.cerrar()
    fin = time.time() + 90
    while p.poll() is None and time.time() < fin:
        time.sleep(1)
    if p.poll() is None:
        p.terminate()
        print('el editor no se cerró solo: lo terminé (era el que abrí yo)')
    print('%s, %.0f s en total' % (gpu.informe(), time.time() - t0))
sys.exit(0 if bien and not gpu.corto else 1)

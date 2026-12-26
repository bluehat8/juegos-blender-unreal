"""Corre DENTRO del juego (lo manda scripts/grabar.py): ejecuta el guion de la persona, un paso por cuadro."""
import builtins
import traceback
import unreal
import juego_base as B

w = B.mundo()
c, pc = B.jugador(w)
B.FIJO = 1 / 30.
S = dict(graba=False)


def filmar(si):
    unreal.SystemLibrary.execute_console_command(w, 'r.DumpingMovie %d' % (-1 if si else 0))
    A = unreal.AudioMixerLibrary            # en Python se llama así, sin «Blueprint»
    if si and not S['graba']:
        A.start_recording_output(w, 0.)
    elif not si and S['graba']:
        S['graba'] = False
        A.stop_recording_output(w, unreal.AudioRecordingExportType.WAV_FILE, SONIDO, '')       # solo deja escribir en Saved/BouncedWavFiles
    S['graba'] = si


Q = dict(w=w, c=c, pc=pc, filmar=filmar)
exec(compile(open(GUION, encoding='utf-8').read(), GUION, 'exec'), Q)
_h = Q['historia']()


def _paso(d):
    r = 'listo'
    try:
        next(_h)
        return
    except StopIteration:
        pass
    except Exception:
        r = traceback.format_exc()
    unreal.unregister_slate_post_tick_callback(builtins._grabar)
    try:
        filmar(False)
    except Exception:
        r += traceback.format_exc()
    B.PRUEBA.clear()
    open(FIN, 'w', encoding='utf-8').write(r)       # siempre: si no, del otro lado esperan de más


builtins._grabar = unreal.register_slate_post_tick_callback(_paso)

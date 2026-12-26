"""Ayudas que comparten todos los scripts: lee juego.json, habla con Unreal, lanza el juego y vigila la temperatura."""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
DEFECTO = dict(fps=30, gpu_max=78, paso=200, apuro=380, camara=1., mano=1., pasos=1., recorrido={})


class Juego:
    """juego.json se busca en la variable JUEGO, en la carpeta actual y en las de arriba."""

    def __init__(self, ruta=None):
        ruta = ruta or os.environ.get('JUEGO') or self._buscar()
        self.ruta = Path(ruta).resolve()
        self.datos = {**DEFECTO, **json.loads(self.ruta.read_text('utf-8'))}

    @staticmethod
    def _buscar():
        aqui = Path.cwd()
        for d in (aqui, *aqui.parents):
            if (d / 'juego.json').exists():
                return d / 'juego.json'
        sys.exit('No encontré juego.json. Crealo con nuevo_proyecto.py o corré esto desde la carpeta del juego.')

    def __getattr__(self, k):
        try:
            return self.__dict__['datos'][k]
        except KeyError:
            raise AttributeError('falta «%s» en %s' % (k, self.__dict__.get('ruta'))) from None

    @property
    def dir_motor(self):
        return Path(self.motor)

    @property
    def uproject(self):
        return Path(self.proyecto)

    @property
    def dir_importar(self):
        return Path(self.importar)

    @property
    def registros(self):
        d = self.dir_importar / 'registros'
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def python_unreal(self):
        return self.dir_motor / 'Engine/Plugins/Experimental/PythonScriptPlugin/Content/Python'

    def exe(self, nombre='UnrealEditor.exe'):
        return self.dir_motor / 'Engine/Binaries/Win64' / nombre


def unreal_abierto():
    # tasklist escribe en cp850: sin esto, un acento corta la lectura.
    t = subprocess.run(['tasklist'], capture_output=True).stdout.decode('cp850', 'replace').lower()
    return [l.split()[1] for l in t.splitlines() if l.startswith('unrealeditor')]


def exigir_cerrado(espera=25):
    # El juego de la prueba anterior tarda unos segundos en terminar de cerrarse.
    fin = time.time() + espera
    while unreal_abierto() and time.time() < fin:
        time.sleep(1)
    if unreal_abierto():
        sys.exit('Unreal ya está abierto (puede ser la persona jugando). No lo toco: pedile que lo cierre.')


class Termometro(threading.Thread):
    """Mide la placa cada 3 s y, si llega al límite, corta el proceso que se le dio (y ningún otro)."""

    def __init__(self, limite, proceso):
        super().__init__(daemon=True)
        self.limite, self.proceso, self.maxima, self.seguir, self.corto = limite, proceso, 0, True, False

    def run(self):
        while self.seguir:
            try:
                r = subprocess.run(['nvidia-smi', '--query-gpu=temperature.gpu', '--format=csv,noheader'], capture_output=True, text=True)
                self.maxima = max(self.maxima, int(r.stdout.split()[0]))
            except (OSError, ValueError, IndexError):
                pass
            if self.maxima >= self.limite and self.proceso.poll() is None:
                self.corto = True
                print('CORTE por temperatura: %d °C' % self.maxima, flush=True)
                self.proceso.terminate()
                return
            time.sleep(3)

    def informe(self):
        self.seguir = False
        return 'GPU máx %d °C' % self.maxima if self.maxima else 'temperatura sin medir (no hay nvidia-smi)'


def lanzar_editor(j):
    return subprocess.Popen([str(j.exe()), str(j.uproject)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def lanzar_juego(j, mapa, ancho=1280, alto=720, ordenes=(), audio=False):
    """El juego de verdad (con Lumen), sin ventana ni sonido y con el tope de cuadros. Con audio=True lo procesa entero, pero no lo manda a los parlantes."""
    o = ','.join(['t.MaxFPS %d' % j.fps, 'DisableAllScreenMessages', *ordenes])
    return subprocess.Popen([str(j.exe()), str(j.uproject), mapa, '-game', '-RenderOffscreen', '-windowed',
                             '-ResX=%d' % ancho, '-ResY=%d' % alto, '-NonRealtimeAudio' if audio else '-nosound', '-ExecCmds=' + o],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Unreal:
    """Conexión con el editor, o con el juego, de ESTE proyecto (si hay otro proyecto abierto, no lo toca)."""

    def __init__(self, j):
        sys.path.insert(0, str(j.python_unreal))
        import remote_execution as rx
        self.j, self.rx, self.n = j, rx, 0
        self.r = rx.RemoteExecution()
        self.r.start()

    def conectar(self, limite=300, proceso=None):
        fin, mio = time.time() + limite, self.j.uproject.stem.lower()
        while time.time() < fin:
            if proceso is not None and proceso.poll() is not None:
                sys.exit('Unreal se cerró antes de responder. Mirá Saved/Logs del proyecto.')
            for n in self.r.remote_nodes:
                if str(n.get('project_name', mio)).lower() == mio:
                    self.r.open_command_connection(n['node_id'])
                    return self
            time.sleep(1)
        sys.exit('Unreal no respondió en %d s.' % limite)

    def archivo(self, ruta, **variables):
        """Corre un archivo de Python dentro de Unreal. Devuelve (salió bien, texto)."""
        r = Path(ruta).resolve().as_posix()
        v = dict(variables, __name__='__main__', __file__=r, JUEGO_JSON=self.j.ruta.as_posix())
        x = self.r.run_command("exec(compile(open(r'%s',encoding='utf-8').read(),r'%s','exec'),%r)" % (r, r, v),
                               unattended=True, exec_mode=self.rx.MODE_EXEC_FILE)
        return bool(x.get('success')), ''.join(o.get('output', '') for o in x.get('output', []))

    def corre(self, codigo, **variables):
        # Se manda siempre como archivo: si el texto suelto nombra un «.py», Unreal lo toma por un nombre de archivo y no corre nada.
        self.n += 1
        f = self.j.registros / ('orden_%d_%d.py' % (os.getpid(), self.n))
        f.write_text(codigo, 'utf-8')
        try:
            return self.archivo(f, **variables)
        finally:
            f.unlink(missing_ok=True)

    def cerrar(self):
        try:
            self.r.stop()
        except Exception:
            pass


# Busca el mundo en juego (sirve con -game y en el editor).
MUNDO = "import unreal\nw=next((o for o in unreal.ObjectIterator(unreal.World) if unreal.GameplayStatics.get_player_controller(o,0)),None)\n"


def esperar_juego(u, proceso, limite=240):
    fin = time.time() + limite
    while time.time() < fin and proceso.poll() is None:
        if 'LISTO' in u.corre(MUNDO + "print('LISTO' if w and unreal.GameplayStatics.get_player_character(w,0) else '')")[1]:
            return True
        time.sleep(2)
    sys.exit('El juego no llegó a empezar.')

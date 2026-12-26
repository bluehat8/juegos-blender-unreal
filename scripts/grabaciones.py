"""Corta grabaciones de verdad y las deja con el nombre de los sonidos del juego: reemplazan a las hechas por código (sonidos_pueblo.py).
  blender -b --factory-startup -P grabaciones.py            (desde la carpeta que tiene juego.json)
Las busca en <importar>/Grabaciones: .wav, .flac, .ogg o .mp3. Las baja la persona (Freesound pide cuenta). Reconoce cada una por el número que Freesound pone al principio del nombre.
Para otra grabación, un renglón más en CORTES: a qué sonido va, cómo se corta, cuántas piezas, cuántos segundos, y los graves que se tiran (Hz).
  cama      un pedazo largo y parejo, cosido para que se repita sin que se note
  golpes    lo que empieza de golpe (una cadena, un crujido)
  tramos    lo más fuerte, con aire antes y después (un perro, un pájaro, un quejido)
Después: sesion.py importar:Escena:mapa. No van al repositorio: cada una tiene su licencia, aunque sea CC0.
"""
import sys
from pathlib import Path
import aud
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import Juego
from sonidos_base import SR, guardar

CORTES = {
    '437078': [('A_Carreta', 'cama', 1, 24., 30, -25)],         # Ox Cart, craigsmith (CC0)
    '36139': [('A_Chillido', 'tramos', 4, 2.2, 150, -22)],      # Carro de Boi, plotzki (CC0)
    '438350': [('A_Cruje', 'golpes', 4, 1.1, 90, -26)],         # Wood Pulley Creak, craigsmith (CC0)
    '513560': [('A_Bufido', 'tramos', 3, 1.4, 60, -25)],        # Cows lowing and snorting, spurioustransients (CC0)
    '663920': [('A_Cadena', 'golpes', 3, 1.2, 200, -28)],       # Chains dragging and rattling, smjosephrn (CC0)
    '705299': [('A_Perro', 'tramos', 4, 7., 140, -27)],         # Dogs barking far, small village at night, felix.blume (CC0)
    '671338': [('A_Pocoyo', 'tramos', 3, 5., 500, -28)],        # Common pauraque at dusk, felix.blume (CC0)
}


def leer(f):
    s = aud.Sound(str(f))
    r, c = s.specs
    x = np.asarray(s.data(), 'f8').reshape(-1, int(c)).mean(1)
    n = int(len(x) * SR / r)
    return x if int(r) == SR else np.interp(np.arange(n) * r / SR, np.arange(len(x)), x)


def sin_graves(x, hz):
    X = np.fft.rfft(x, 2 ** int(np.ceil(np.log2(len(x)))))
    f = np.fft.rfftfreq(2 * (len(X) - 1), 1 / SR)
    return np.fft.irfft(X * (1 - 1 / (1 + (f / hz) ** 4)))[:len(x)]


def fuerza(x, paso=.02):
    m = int(paso * SR)
    return np.sqrt((x[:len(x) // m * m].reshape(-1, m) ** 2).mean(1) + 1e-12)


def cortar(x, como, cuantos, s):
    n, m = int(s * SR), int(.02 * SR)
    e = fuerza(x)
    if como == 'cama':
        c = int(2. * SR)
        L = min(n + c, len(x))
        w = np.lib.stride_tricks.sliding_window_view(np.log(e), max(2, L // m - 1))
        i = int(np.argmin(w.std(1) - .3 * w.mean(1))) * m               # donde menos cambia: ahí un bucle no se delata
        y = x[i:i + L].copy()
        c = min(c, len(y) // 4)
        k = np.linspace(0, 1, c)
        y[:c] = y[:c] * np.sqrt(k) + y[-c:] * np.sqrt(1 - k)
        return [y[:-c]]
    antes = .03 if como == 'golpes' else .25
    q = np.maximum(0, np.diff(np.log(e), prepend=np.log(e[0]))) * e if como == 'golpes' else np.convolve(e, np.ones(int(s / .02)), 'valid') / (s / .02)
    R, q = [], q.copy()
    while len(R) < cuantos and q.max() > 0:
        i = int(q.argmax())
        a = max(0, i * m - int(antes * SR if como == 'golpes' else 0))
        y = x[a:a + n].copy()
        q[max(0, i - int(s / .02)):i + int(s / .02)] = 0                # que no se pisen: cada pieza, otro momento
        if len(y) < n * .7:
            continue
        f, g = int(.008 * SR), int(min(.3, s * .25) * SR)
        y[:f] *= np.linspace(0, 1, f)
        y[-g:] *= np.linspace(1, 0, g) ** 1.5
        R.append(y)
    return R


if __name__ == '__main__':
    j = Juego()
    D = j.dir_importar / 'Grabaciones'
    F = [f for f in sorted(D.glob('*')) if f.suffix.lower() in ('.wav', '.flac', '.ogg', '.mp3', '.aif', '.aiff')] if D.is_dir() else []
    if not F:
        sys.exit('No hay grabaciones en %s' % D)
    for f in F:
        C = CORTES.get(f.name.split('_')[0])
        if not C:
            print('no sé para qué es:', f.name, '(agregala en CORTES)')
            continue
        x = leer(f)
        for nombre, como, cuantos, s, hz, db in C:
            P = cortar(sin_graves(x, hz), como, cuantos, s)
            for i, y in enumerate(P):
                print(f.name[:40], '→', guardar(j.dir_importar / 'Sonidos', nombre + ('_%d' % (i + 1) if cuantos > 1 else ''), y, db))
            if len(P) < cuantos:
                print('  salieron %d de %d' % (len(P), cuantos))

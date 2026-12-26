"""Sonidos de base hechos por cuenta (sin licencias que cuidar): sirven para ambientar desde el primer día.
Para el juego final conviene reemplazar los de la naturaleza por grabaciones reales con licencia libre (ver references/sonido.md).
  python sonidos_base.py [carpeta] [A_Grillos A_Lago ...]      (necesita numpy: sirve el Python que trae Blender)
Los ambientes duran 20 a 40 s y se repiten sin que se note la unión.
"""
import sys
import wave
from pathlib import Path
import numpy as np

SR = 48000


def ruido(n, f0, f1, s, pend=0.):
    """Ruido periódico entre f0 y f1 Hz; pend: caída en potencias de la frecuencia. Al ser periódico, el bucle no tiene costura."""
    r = np.random.default_rng(s)
    f = np.fft.rfftfreq(n, 1 / SR)
    b = 1 / (1 + (f0 / np.maximum(f, 1e-3)) ** 6) / (1 + (f / f1) ** 6) * np.maximum(f, 20.) ** -pend
    x = np.fft.irfft(b * np.exp(2j * np.pi * r.random(len(f))), n)
    return x / np.sqrt((x ** 2).mean())


def lento(n, ciclos, s, lo=0., hi=1.):
    """Curva suave y periódica entre lo y hi, para que nada suene parejo."""
    r, t, x = np.random.default_rng(s), np.arange(n) / n, np.zeros(n)
    for k in range(1, ciclos + 1):
        x += np.sin(2 * np.pi * (k * t + r.random())) / k ** .5
    x = (x - x.min()) / (x.max() - x.min())
    return lo + (hi - lo) * x


def tono(n, hz, fase=0.):
    # Se acomoda al número entero de ciclos más cercano: así cierra justo.
    return np.sin(2 * np.pi * (round(hz * n / SR) * np.arange(n) / n + fase))


def poner(x, g, i, v=1.):
    x[np.arange(i, i + len(g)) % len(x)] += g * v


def guardar(D, nombre, x, db=-20., pico=.89):
    x = np.asarray(x, float)
    x = x * 10 ** (db / 20) / np.sqrt((x ** 2).mean())
    x *= min(1., pico / np.abs(x).max())
    with wave.open(str(D / (nombre + '.wav')), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
    return '%s %.1f s' % (nombre, len(x) / SR)


def dron():
    # Música de fondo inquietante: notas graves apenas desafinadas, que laten entre sí, con aire lejano.
    n, x = 40 * SR, 0.
    for i, (hz, v) in enumerate(((55, 1.), (55.45, .8), (82.4, .5), (82.9, .4), (110.2, .28), (130.5, .18), (164.2, .10))):
        x = x + v * tono(n, hz, i * .17) * lento(n, 3, i, .25, 1)
    return x + .10 * ruido(n, 90, 900, 5, .8) * lento(n, 4, 9, .2, 1)


def viento():
    n = 30 * SR
    return ruido(n, 60, 700, 1, .7) * lento(n, 7, 2, .25, 1) + .35 * ruido(n, 1500, 7000, 3, .5) * lento(n, 9, 4, 0, 1) ** 2


def grillos():
    # Cada insecto canta a su ritmo y a su distancia; el fondo parejo es el resto del campo.
    n, r = 24 * SR, np.random.default_rng(12)
    x = .16 * ruido(n, 4200, 6200, 6) * lento(n, 5, 7, .6, 1)
    for _ in range(11):
        hz, pulsos, per, v, i = r.uniform(3600, 5600), r.integers(2, 5), r.uniform(.45, 1.3), r.uniform(.08, 1) ** 1.5, r.uniform(0, 1)
        t = np.arange(int(.018 * SR)) / SR
        g = np.sin(2 * np.pi * hz * t) * np.hanning(len(t))
        while i < 24:
            if r.random() > .07:
                for k in range(pulsos):
                    poner(x, g, int((i + k * .030) * SR), v)
            i += per * r.uniform(.96, 1.05)
    return x


def lago():
    # Olas chicas contra la orilla: golpes de agua irregulares con burbujas.
    n, r = 30 * SR, np.random.default_rng(21)
    x, i = .25 * ruido(n, 120, 1400, 8, .8), 0.
    while i < 30:
        d = r.uniform(.7, 1.8)
        m = int(d * SR)
        t = np.linspace(0, 1, m)
        poner(x, ruido(m, 250, r.uniform(1200, 3200), int(i * 97) + 3, .5) * (t ** .6) * (1 - t) ** 2 * 5, int(i * SR), r.uniform(.3, 1))
        for _ in range(r.integers(2, 7)):
            f, q = r.uniform(400, 1300), np.arange(int(r.uniform(.02, .06) * SR)) / SR
            poner(x, np.sin(2 * np.pi * (f * q + f * 3 * q ** 2)) * np.exp(-q * 70), int((i + r.uniform(.1, d)) * SR), r.uniform(.1, .7))
        i += r.uniform(1.1, 2.9)
    return x


def cascada():
    n = 20 * SR
    return ruido(n, 80, 9000, 30, .45) * lento(n, 12, 31, .85, 1) + .5 * ruido(n, 40, 220, 32, .3)


def bajo_agua():
    n = 24 * SR
    x, r = ruido(n, 30, 260, 40, .8) * lento(n, 5, 41, .5, 1), np.random.default_rng(42)
    for _ in range(26):
        f, t = r.uniform(180, 520), np.arange(int(.09 * SR)) / SR
        poner(x, np.sin(2 * np.pi * (f * t + f * 2.2 * t ** 2)) * np.exp(-t * 34), r.integers(n), r.uniform(.1, .6))
    return x


def zumbido():
    # Tubo fluorescente: zumbido de la red (60 Hz, como en Nicaragua) y sus armónicos, con el chillido del balasto.
    n = 20 * SR
    return sum(v * tono(n, 60 * k, k * .13) for k, v in ((2, 1.), (4, .55), (6, .35), (8, .2), (12, .12), (20, .05))) * lento(n, 6, 50, .85, 1) + .05 * ruido(n, 2500, 7500, 51)


def carreta():
    # Rueda de madera sin engrasar que pasa lejos: chirrido que sube y baja con cada vuelta, golpes y huesos de cadena.
    n, r = 28 * SR, np.random.default_rng(60)
    t = np.arange(n) / SR
    v = 2 * np.pi * np.cumsum(480 + 95 * np.sin(2 * np.pi * t * 11 / 28) + 40 * np.sin(2 * np.pi * t * 29 / 28)) / SR
    x = (np.sin(v) + .6 * np.sin(2.01 * v) + .35 * np.sin(3.02 * v)) * np.clip(np.sin(2 * np.pi * t * 11 / 28 + .6), 0, 1) ** 2 * lento(n, 9, 61, .3, 1)
    i = 0.
    while i < 28:
        m = int(.16 * SR)
        poner(x, ruido(m, 60, 420, int(i * 50) + 1, .4) * np.exp(-np.arange(m) / SR * 30), int(i * SR), r.uniform(.5, 1.4))
        for _ in range(r.integers(0, 4)):
            q = np.arange(int(.05 * SR)) / SR
            f = r.uniform(1700, 4200)
            poner(x, (np.sin(2 * np.pi * f * q) + .6 * np.sin(2 * np.pi * f * 1.53 * q)) * np.exp(-q * 90), int((i + r.uniform(0, .5)) * SR), r.uniform(.05, .3))
        i += r.uniform(.42, .72)
    p = .15 + .85 * np.sin(np.pi * t / 28) ** 2       # se acerca y se va
    return (x * .5 + .12 * ruido(n, 60, 500, 62, .6)) * p


def chapuzon():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    return ruido(n, 90, 5200, 70, .5) * (np.minimum(t / .012, 1) * np.exp(-t * 4.2)) + .7 * ruido(n, 40, 300, 71) * np.exp(-t * 6) * np.minimum(t / .01, 1)


def linterna():
    n = int(.22 * SR)
    t, x = np.arange(n) / SR, np.zeros(n)
    for i, f, v in ((.004, 2300, 1.), (.052, 1500, .7)):
        q = np.maximum(t - i, 0)
        x += v * (t >= i) * (np.sin(2 * np.pi * f * q) + .5 * ruido(n, 900, 9000, int(f))) * np.exp(-q * 160)
    return x


def revela():
    # Se abre la capucha: un golpe grave, huesos que crujen y una bocanada de aire al revés que se corta en seco.
    n = int(2.6 * SR)
    t = np.arange(n) / SR
    x = 1.3 * np.sin(2 * np.pi * (34 * t + 26 * (1 - np.exp(-t * 7)) / 7)) * np.exp(-t * 2.4) * np.minimum(t / .004, 1)
    r = np.random.default_rng(91)
    for i in range(17):
        m = int(r.uniform(.006, .030) * SR)
        poner(x, ruido(m, 500, 3800, 300 + i, .3) * np.exp(-np.arange(m) / m * 4), int((.05 + 1.1 * (i / 17) ** 1.4) * SR), r.uniform(.25, .8))
    q = np.clip(t / 1.5, 0, 1) ** 3 * (t < 1.5)
    x += .75 * (ruido(n, 260, 2600, 320, .8) + .5 * ruido(n, 2600, 7000, 321)) * q
    return x + .25 * sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate((61.7, 65.4, 92.5))) * np.exp(-t * 1.1) * np.minimum(t / .02, 1)


def paso(piso, k):
    """Una pisada: el talón, el pie que rueda y la punta. k cambia todo un poco: dos iguales seguidas suenan a grabación."""
    r = np.random.default_rng(700 + 31 * k + dict(Tierra=0, Piedra=1000, Madera=2000)[piso])
    n = int(.42 * SR)
    t, x = np.arange(n) / SR, np.zeros(n)
    punta = r.uniform(.095, .135)

    def golpe(t0, v, hz, dura, f0, f1, seco):
        """Cuerpo grave que cae de tono, más el roce de la suela."""
        q = np.maximum(t - t0, 0.)
        on = (t >= t0) * np.minimum(q / .0015, 1.)
        fase = 2 * np.pi * (hz * q + hz * .55 * dura * (1 - np.exp(-q / dura)))
        return v * on * (np.sin(fase) * np.exp(-q / dura) + seco * ruido(n, f0, f1, int(r.integers(1e6)), .35) * np.exp(-q / (dura * .55)))

    def granos(t0, t1, cuantos, v, f0, f1):
        """Arenilla: muchos chasquidos mínimos, más juntos al principio."""
        for _ in range(cuantos):
            m = int(r.uniform(.0008, .0045) * SR)
            i = int((t0 + (t1 - t0) * r.random() ** 1.5) * SR)
            poner(x, ruido(max(m, 64), f0, f1, int(r.integers(1e6))) * np.exp(-np.arange(max(m, 64)) / max(m, 64) * 4.5), i, v * r.uniform(.25, 1.))
    if piso == 'Tierra':
        x += golpe(.004, 1., r.uniform(58, 72), .034, 90, 900, .55) + golpe(punta, .38, r.uniform(75, 92), .026, 160, 1500, .75)
        granos(.0, .26, int(r.integers(70, 100)), .30, 700, 5200)
        q = np.clip((t - .03) / .05, 0, 1) * np.exp(-np.maximum(t - .08, 0) / .06)
        x += .16 * q * ruido(n, 500, 3200, int(r.integers(1e6)), .5)                  # el pie arrastra apenas
    elif piso == 'Piedra':
        x += golpe(.003, .75, r.uniform(120, 150), .018, 700, 4200, 1.0) + golpe(punta, .42, r.uniform(165, 200), .014, 900, 5200, 1.1)
        for hz, v, d in ((r.uniform(390, 460), .26, .022), (r.uniform(860, 990), .14, .012)):
            q = np.maximum(t - .003, 0.)
            x += v * (t >= .003) * np.sin(2 * np.pi * hz * q) * np.exp(-q / d)
        granos(.01, .20, int(r.integers(22, 38)), .16, 1800, 8000)
    else:
        x += golpe(.003, .7, r.uniform(84, 100), .050, 200, 1700, .5) + golpe(punta, .36, r.uniform(110, 130), .036, 300, 2200, .5)
        for hz, v, d in ((158, .42, .075), (251, .30, .055), (417, .17, .034), (655, .09, .020)):    # la tabla, hueca abajo
            q = np.maximum(t - .003, 0.)
            x += v * (t >= .003) * np.sin(2 * np.pi * hz * r.uniform(.95, 1.05) * q) * np.exp(-q / d)
        if k % 4 == 3:                                                                               # una de cada cuatro, cruje
            q = np.clip((t - .10) / .24, 0, 1)
            f = 2 * np.pi * np.cumsum(330 + 210 * q + 24 * np.sin(2 * np.pi * 19 * t)) / SR
            x += .20 * np.sin(np.pi * q) ** 2 * sum(np.sin(f * a) / a for a in (1, 2, 3, 5))
        granos(.01, .16, 14, .08, 1200, 5000)
    return x * np.minimum((.42 - t) / .06, 1.)


PISOS, VARIANTES = dict(Tierra=-27, Piedra=-29, Madera=-26), 4
TODOS = dict(A_Dron=(dron, -24), A_Viento=(viento, -26), A_Grillos=(grillos, -28), A_Lago=(lago, -26), A_Cascada=(cascada, -22), A_BajoAgua=(bajo_agua, -24),
             A_Zumbido=(zumbido, -32), A_Carreta=(carreta, -24), A_Chapuzon=(chapuzon, -20), A_Linterna=(linterna, -24), A_Revela=(revela, -17),
             **{'A_Paso_%s_%d' % (p, k + 1): ((lambda p=p, k=k: paso(p, k)), db) for p, db in PISOS.items() for k in range(VARIANTES)})
if __name__ == '__main__':
    arg = sys.argv[1:]
    if arg and arg[0] not in TODOS:
        D, arg = Path(arg[0]), arg[1:]
    else:
        from comun import Juego
        D = Juego().dir_importar / 'Sonidos'
    D.mkdir(parents=True, exist_ok=True)
    for k in arg or TODOS:
        print(guardar(D, k, TODOS[k][0](), TODOS[k][1]))

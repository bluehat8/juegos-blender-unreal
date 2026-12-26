"""La carreta y la noche de un pueblo nicaragüense, hechas por cuenta. Nada de grillos de catálogo: el pocoyo, el perrozompopo, las ranas túngara,
los perros que se callan de golpe, las tejas que chocan, un rosario detrás de una pared y algo que camina en el techo.
  python sonidos_pueblo.py [carpeta] [A_Chillido A_Rezo ...]
Si en <importar>/Grabaciones hay grabaciones de verdad, grabaciones.py corta de ahí las mismas piezas y reemplaza a estas (ver references/sonido.md).
"""
import sys
from pathlib import Path
import numpy as np
from sonidos_base import SR, guardar, lento, poner, ruido


# ---------------------------------------------------------------- herramientas
def justo(n):
    """El largo que la transformada resuelve rápido."""
    return min(k * 2 ** int(np.ceil(np.log2(n / k))) for k in (1, 3, 5, 9))


def modos(x, M):
    """Hace sonar un cuerpo: M = [(Hz, cuánto resuena, fuerza)]. Es lo que distingue un golpe en madera de uno en teja o en hierro."""
    n, m = len(x), justo(len(x) * 2)
    f = np.fft.rfftfreq(m, 1 / SR)[1:]
    H = np.zeros(m // 2 + 1, complex)
    for hz, q, g in M:
        H[1:] += g / (1 + 1j * q * (f / hz - hz / f))
    return np.fft.irfft(np.fft.rfft(x, m) * H, m)[:n]


def lejos(x, corte, cola=1.1, mezcla=.5, ecos=((.11, .32), (.19, .22), (.31, .14)), s=1):
    """La distancia: se van los agudos, y el sonido vuelve de las fachadas y del monte."""
    n = len(x) + int((cola + .4) * SR)
    y = np.concatenate([x, np.zeros(n - len(x))])
    m = int(cola * SR)
    h = np.random.default_rng(s).normal(size=m) * np.exp(-np.arange(m) / m * 6.) * np.minimum(np.arange(m) / (.02 * SR), 1)
    h /= np.sqrt((h ** 2).sum())
    L = justo(2 * n)
    r = np.fft.irfft(np.fft.rfft(y, L) * np.fft.rfft(h, L), L)[:n]
    d = y.copy()
    for t, v in ecos:
        k = int(t * SR)
        d[k:] += v * y[:n - k]
    z = d + mezcla * r
    f = np.fft.rfftfreq(L, 1 / SR)
    return np.fft.irfft(np.fft.rfft(z, L) / (1 + (f / corte) ** 4) ** .5, L)[:n]


def tirones(hz, r, roto=.12):
    """Fricción que se pega y se suelta: un pulso por tirón, nunca iguales. hz: tirones por segundo en cada muestra."""
    x, fase = np.zeros(len(hz)), np.cumsum(hz) / SR
    k = np.flatnonzero(np.diff(np.floor(fase)) > 0)
    k = np.clip(k + (r.normal(0, roto, len(k)) * SR / hz[k]).astype(int), 0, len(x) - 1)
    np.add.at(x, k, r.uniform(.35, 1., len(k)) * np.where(r.random(len(k)) < .1, 1.8, 1.))
    return x


def curva(n, P):
    """Curva por puntos (segundo, valor), con las esquinas redondeadas."""
    # Se calcula a un ritmo treinta veces menor y se estira: suena igual y no tarda.
    q, m = np.arange(0, n + 32, 32), 15
    y = np.convolve(np.pad(np.interp(q / SR, *zip(*P)), m, 'edge'), np.hanning(2 * m + 1) / np.hanning(2 * m + 1).sum(), 'same')[m:-m]
    return np.interp(np.arange(n), q, y)


borde = lambda n, a=.01, b=.05: np.minimum(np.minimum(np.arange(n) / (a * SR), 1), np.minimum((n - 1 - np.arange(n)) / (b * SR), 1))
MADERA = ((96, 9, .9), (183, 14, 1.), (312, 18, .8), (471, 20, .6), (735, 24, .42), (1120, 26, .28), (1690, 28, .16), (2450, 30, .09))


def tabla_(n, r, golpes, fuerza=1.):
    """Tablas que se sacuden: golpes = [(segundo, fuerza)]."""
    x = np.zeros(n)
    for t, v in golpes:
        m = int(.004 * SR)
        poner(x, ruido(max(m, 64), 80, 6000, int(r.integers(1e6)), .3)[:m] * np.hanning(m), int(t * SR), v)
    return fuerza * modos(x, [(f * r.uniform(.93, 1.07), q, g) for f, q, g in MADERA])


# ---------------------------------------------------------------- la carreta
def rodar():
    """Lo que suena siempre mientras anda: la rueda que muele tierra y piedritas, el fondo grave de la caja y tablas flojas."""
    n, r = 26 * SR, np.random.default_rng(400)
    x = 1.1 * ruido(n, 34, 105, 401, .4) * lento(n, 34, 402, .25, 1.) + .5 * ruido(n, 160, 900, 403, .8) * lento(n, 40, 404, .2, 1.)
    g = lento(n, 46, 405, .05, 1.) ** 2
    for i in r.integers(0, n, 5200):                                      # granos que revientan bajo la rueda
        if r.random() < g[i]:
            m = int(r.uniform(.0008, .006) * SR)
            t = np.arange(m)
            poner(x, np.sin(2 * np.pi * r.uniform(500, 3800) / SR * t + r.uniform(0, 6)) * np.exp(-t / m * 5) * r.normal(1, .6, m), i, r.uniform(.1, 1.) ** 2 * 2.2)
    x += tabla_(n, r, [(t, r.uniform(.1, .7)) for t in r.uniform(0, 25.8, 90)], .8)
    return x


def chillido(k):
    """El eje de palo sin sebo: una vuelta, un quejido. Sube, se quiebra y baja."""
    r = np.random.default_rng(420 + k)
    d = (1.9, 1.35, 2.3, 1.6)[k]
    n, a, b = int(d * SR), r.uniform(230, 300), r.uniform(430, 610)
    hz = curva(n, ((0, a), (d * .30, b), (d * .52, b * r.uniform(.86, .95)), (d * .60, b * 1.12), (d, a * .82))) * (1 + .012 * lento(n, 60, 421 + k, -1, 1))
    x = tirones(hz, r, .035) + .6 * tirones(hz / 2, r, .05)               # a media velocidad se le mete un ronquido
    x = modos(x, [(hz_ * r.uniform(.94, 1.06), q, g) for hz_, q, g in ((410, 7, .7), (690, 9, 1.), (1240, 10, .9), (1980, 11, .6), (2900, 12, .36), (4300, 12, .16))])
    v = curva(n, ((0, 0), (d * .12, .5), (d * .34, 1.), (d * .50, .55), (d * .60, 1.), (d * .8, .45), (d, 0))) * lento(n, int(30 * d), 422 + k, .55, 1.)
    x = np.tanh(x / np.abs(x).max() * 2.6) * v
    return lejos(x, 5200, .5, .16, ((.07, .16), (.13, .10)), 423 + k)


def cruje(k):
    """Madera que carga peso: tirones lentos, contables."""
    r = np.random.default_rng(440 + k)
    d = r.uniform(.6, 1.2)
    n = int(d * SR)
    x = tirones(curva(n, ((0, r.uniform(14, 26)), (d * .5, r.uniform(48, 95)), (d, r.uniform(10, 24)))), r, .25)
    x = modos(x, [(f * r.uniform(.9, 1.15) * 1.25, q * .8, g) for f, q, g in MADERA[1:]])
    return x * curva(n, ((0, .3), (d * .4, 1.), (d, 0))) * borde(n)


def golpe(k):
    """La rueda cae en el bache: el peso, y después todo lo que estaba suelto."""
    r = np.random.default_rng(460 + k)
    n = int(1.15 * SR)
    t = np.arange(n) / SR
    x = 1.5 * np.sin(2 * np.pi * (r.uniform(38, 46) * t + 34 * .035 * (1 - np.exp(-t / .035)))) * np.exp(-t / .11) * np.minimum(t / .002, 1)
    x += .8 * ruido(n, 50, 380, 461 + k, .5) * np.exp(-t / .05)
    x += tabla_(n, r, [(.004, 3.)] + [(.03 + .5 * r.random() ** 1.6, r.uniform(.3, 1.5)) for _ in range(int(r.integers(7, 13)))], 1.5)
    return x * borde(n, .001, .2)


def cadena(k):
    r = np.random.default_rng(480 + k)
    n = int(1.3 * SR)
    x = np.zeros(n)
    for _ in range(int(r.integers(12, 22))):
        i, t = int(.75 * r.random() ** 1.5 * SR), np.arange(int(.30 * SR)) / SR
        f = r.uniform(1500, 2900)
        poner(x, sum(g * np.sin(2 * np.pi * f * a * t + r.uniform(0, 6)) * np.exp(-t * d) for a, g, d in ((1, 1, 26), (1.83, .7, 34), (2.71, .5, 48), (3.94, .3, 70))), i, r.uniform(.1, 1.) ** 1.5 * np.exp(-i / SR * 1.8))
    return (x + .12 * ruido(n, 900, 5000, 481 + k) * np.exp(-np.arange(n) / SR * 5)) * borde(n, .001, .3)


def casco(k):
    """Pezuña partida en tierra: sorda, con un chasquido chico cuando se juntan las dos uñas."""
    r = np.random.default_rng(500 + k)
    n = int(.34 * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * (r.uniform(62, 78) * t + 40 * .02 * (1 - np.exp(-t / .02)))) * np.exp(-t / .045) + .7 * ruido(n, 110, 1100, 501 + k, .5) * np.exp(-t / .030)
    c = np.maximum(t - r.uniform(.012, .03), 0)
    x += .16 * (c > 0) * np.sin(2 * np.pi * r.uniform(700, 1050) * c) * np.exp(-c / .008)
    for _ in range(26):
        m = int(r.uniform(.001, .005) * SR)
        poner(x, r.normal(0, 1, m) * np.exp(-np.arange(m) / m * 4), int(r.uniform(.01, .2) ** 1. * SR), r.uniform(.02, .16))
    return x * borde(n, .001, .1)


def bufido(k):
    """Aire por la nariz de un animal grande: le tiemblan los ollares."""
    r = np.random.default_rng(520 + k)
    d = (.95, 1.25, .75)[k]
    n = int(d * SR)
    t = np.arange(n) / SR
    x = modos(ruido(n, 120, 6500, 521 + k, .35), ((430, 3, 1.), (980, 4, .8), (2100, 4, .5), (3400, 4, .25)))
    v = curva(n, ((0, 0), (.05, 1.), (d * .45, .55), (d, 0)))
    return x * v * (1 - .55 * np.clip(np.sin(2 * np.pi * np.cumsum(np.interp(t, (0, d), (34, 17))) / SR), 0, 1)) + .5 * np.sin(2 * np.pi * 58 * t) * v ** 2 * x.std()


# ---------------------------------------------------------------- la noche
VOCAL = dict(a=(730, 1150, 2500), e=(520, 1800, 2500), i=(300, 2200, 3000), o=(480, 880, 2400), u=(330, 780, 2300))


def garganta(hz, r, aire=.05, brillo=1.):
    """La voz antes de la boca: pulsos con su soplo."""
    f = np.cumsum(hz * (1 + .006 * lento(len(hz), max(2, len(hz) // 3000), int(r.integers(1e6)), -1, 1))) / SR
    x = sum(np.sin(2 * np.pi * a * f) / a ** brillo * (a * hz < 5000) for a in range(1, 26))
    return x + aire * ruido(len(hz), 300, 5000, int(r.integers(1e6)), .3)


def ladrido(r, tono, grande):
    d = r.uniform(.13, .20)
    n = int(d * SR)
    x = garganta(curva(n, ((0, tono * .72), (d * .28, tono * 1.18), (d, tono * .55))), r, .38, .8)
    x = np.tanh(modos(x, ((620 * grande, 4, 1.), (1250 * grande, 5, .8), (2500 * grande, 6, .35))) * 1.6)
    return x * curva(n, ((0, 0), (.010, 1.), (d * .5, .6), (d, 0)))


def perro(k, corte=1900):
    """Un perro de otra cuadra. Cada uno con su voz y su manera."""
    r = np.random.default_rng(540 + k)
    x, t, tono, g = np.zeros(int(6.5 * SR)), .05, (330, 430, 270, 510)[k], (1., 1.12, .88, 1.25)[k]
    for _ in range(int(r.integers(2, 4))):
        for _ in range(int(r.integers(2, 5))):
            if t < 6.1:
                poner(x, ladrido(r, tono * r.uniform(.92, 1.08), g), int(t * SR), r.uniform(.6, 1.))
            t += r.uniform(.30, .52)
        t += r.uniform(.6, 1.5)
    return lejos(x, corte, 1.3, .55, s=541 + k)


def perros_corte():
    """Todos los perros del pueblo a la vez, desesperados… y de golpe ninguno. Queda solo el eco."""
    r = np.random.default_rng(560)
    fin = 4.6
    x = np.zeros(int(fin * SR))
    for tono, g, v, t0 in ((330, 1., 1., 0.), (450, 1.12, .7, .5), (265, .86, .8, .9), (540, 1.25, .5, 1.3), (390, 1.05, .45, 1.6)):
        t = t0
        while t < fin - .02:
            b = ladrido(r, tono * r.uniform(.95, 1.22), g)
            i = int(t * SR)
            b = b[:len(x) - i]
            x[i:i + len(b)] += b * v * (.45 + .55 * t / fin)
            t += r.uniform(.21, .36)
    x *= np.minimum((len(x) - np.arange(len(x))) / (.004 * SR), 1)
    return lejos(x, 2300, 2.2, .6, ((.13, .34), (.24, .24), (.41, .16), (.68, .10)), 561)


def aullido(k):
    r = np.random.default_rng(570 + k)
    d = (3.6, 4.4)[k]
    n, h = int(d * SR), (560, 480)[k]
    t = np.arange(n) / SR
    hz = curva(n, ((0, h * .55), (.5, h), (d * .55, h * 1.04), (d * .8, h * .86), (d, h * .52))) * (1 + .012 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t - .7, 0, 1))
    x = modos(garganta(hz, r, .10, 1.7), ((520, 3, 1.), (1050, 5, .5), (2300, 6, .12)))
    return lejos(x * curva(n, ((0, 0), (.4, .8), (d * .5, 1.), (d * .85, .4), (d, 0))), 1700, 2.4, .8, s=571 + k)


def pocoyo(k):
    """El pocoyo (Nyctidromus albicollis), que canta en los caminos de noche: unos toquecitos y un silbido áspero que sube y cae."""
    r = np.random.default_rng(580 + k)
    x, t = np.zeros(int(5.2 * SR)), .1
    for _ in range(2 if k < 2 else 1):
        for _ in range(int(r.integers(1, 4))):
            m = int(.06 * SR)
            poner(x, np.sin(2 * np.pi * np.cumsum(np.linspace(1000, 820, m)) / SR) * np.hanning(m), int(t * SR), .35)
            t += r.uniform(.14, .19)
        d = r.uniform(.60, .74)
        m = int(d * SR)
        q = np.arange(m) / SR
        f = np.cumsum(curva(m, ((0, 1050), (d * .30, 2050 * r.uniform(.96, 1.03)), (d * .46, 1980), (d, 1080)))) / SR
        poner(x, (np.sin(2 * np.pi * f) + .22 * np.sin(4 * np.pi * f)) * (1 - .45 * (.5 + .5 * np.sin(2 * np.pi * 84 * q))) * curva(m, ((0, 0), (d * .25, 1.), (d * .5, .9), (d, 0))), int(t * SR))
        t += d + r.uniform(1.6, 2.1)
    return lejos(x, 4200, 1., .35, s=581 + k)


def perrozompopo(k):
    """El de las paredes: chac, chac, chac, cada vez más bajito."""
    r = np.random.default_rng(590 + k)
    x, t = np.zeros(int(2.3 * SR)), .02
    N = (7, 5, 9)[k]
    for i in range(N):
        for a, v in ((0, 1.), (.011, .6)):
            m = int(.007 * SR)
            poner(x, r.normal(0, 1, m) * np.exp(-np.arange(m) / m * 4), int((t + a) * SR), v * (1 - .6 * i / N))
        t += r.uniform(.17, .23)
    x = modos(x, ((1500, 5, .5), (2450, 8, 1.), (3600, 9, .7), (5200, 9, .3)))
    return lejos(x, 7000, .45, .30, ((.023, .4), (.041, .25)), 591 + k)


def ranas():
    """Ranas túngara, las de los charcos de Nicaragua: un silbido que se cae y, si hay competencia, un «chac» al final."""
    n, r = 30 * SR, np.random.default_rng(600)
    x = .05 * ruido(n, 2600, 5200, 601) * lento(n, 9, 602, .4, 1.)
    for _ in range(9):
        per, f, v, i = r.uniform(1.7, 3.1), r.uniform(.9, 1.12), r.uniform(.12, 1.) ** 1.6, r.uniform(0, 2)
        while i < 30:
            if r.random() > .22:
                m = int(.34 * SR)
                q = np.arange(m) / SR
                h = 2 * np.pi * np.cumsum(f * (430 + 520 * np.exp(-q * 9))) / SR
                poner(x, (np.sin(h) + .4 * np.sin(2 * h) + .22 * np.sin(3 * h)) * curva(m, ((0, 0), (.03, 1.), (.22, .5), (.34, 0))), int(i * SR), v)
                for c in range(int(r.integers(0, 3))):
                    m = int(.045 * SR)
                    h = 2 * np.pi * 240 * f * np.arange(m) / SR
                    poner(x, sum(np.sin(a * h) for a in range(1, 11)) * np.hanning(m) * .3, int((i + .33 + c * .07) * SR), v)
            i += per * r.uniform(.85, 1.2)
    return x


def tejas():
    """El viento en los techos: silba por las rendijas y de a ratos una teja golpea contra otra."""
    n, r = 34 * SR, np.random.default_rng(620)
    v = lento(n, 8, 621, 0, 1.) ** 1.6
    x = ruido(n, 70, 600, 622, .7) * (.15 + v) + .30 * ruido(n, 1200, 6000, 623, .5) * v ** 2
    for i, hz in enumerate((410, 565, 760, 1130)):                        # cada rendija, su nota; solo en la racha
        x += .38 * ruido(n, hz * .975, hz * 1.03, 624 + i) * np.clip(np.roll(v, i * SR // 3) - .45, 0, 1) ** 1.5 * lento(n, 24, 630 + i, .1, 1.)
    y = np.zeros(n)
    for _ in range(46):
        i = int(r.integers(n))
        if v[i] > .35:
            for a in range(int(r.integers(1, 4))):
                m = int(.002 * SR)
                poner(y, r.normal(0, 1, m) * np.hanning(m), i + int(a * r.uniform(.03, .09) * SR), v[i] * r.uniform(.3, 1.) * .7 ** a)
    return x + 9. * modos(y, ((880, 22, .8), (1430, 26, 1.), (2240, 30, .7), (3350, 30, .35)))


def techo(k):
    """Algo camina en el techo. No es un gato: pesa. Unos pasos, una espera… y sigue, más cerca."""
    r = np.random.default_rng(640 + k)
    n = int((4.6, 5.4, 3.9)[k] * SR)
    x, y, t = np.zeros(n), np.zeros(n), .1
    P = (.0, .72, .70, 1.65, .62) if k == 0 else (.0, .85, .80, .78, 1.7) if k == 1 else (.0, .6, .34, .30)
    for d in P:
        t += d
        i, m = int(t * SR), int(.22 * SR)
        q = np.arange(m) / SR
        poner(x, np.sin(2 * np.pi * (r.uniform(70, 88) * q + .5 * (1 - np.exp(-q / .02)))) * np.exp(-q / .055), i, 1.)
        for a in range(int(r.integers(2, 5))):
            m = int(.0025 * SR)
            poner(y, r.normal(0, 1, m) * np.hanning(m), i + int(r.uniform(0, .13) * SR), r.uniform(.3, 1.))
    if k == 2:                                                            # la última resbala: arrastra una teja
        i, m = int((t + .28) * SR), int(.75 * SR)
        x[i:i + m] += (.5 * ruido(m, 700, 4200, 645, .4) * curva(m, ((0, 0), (.1, .7), (.5, 1.), (.75, 0))) * lento(m, 24, 646, .2, 1.))[:max(0, n - i)]
    return lejos(x + 7. * modos(y, ((760, 20, 1.), (1310, 24, .9), (2080, 28, .5), (3100, 28, .2))), 2600, .5, .25, ((.03, .3),), 641 + k)


def frase(r, tono, d, sil=5.4, cae=.86):
    """Alguien que reza sin que se entienda: sílabas parejas, casi en una sola nota, que cae al final."""
    n, N = int(d * SR), int(d * sil)
    hz = curva(n, ((0, tono * .97), (d * .15, tono), (d * .75, tono * 1.01), (d * .9, tono * .95), (d, tono * cae)))
    V = [VOCAL[r.choice(list('aaeeioou'))] for _ in range(N + 1)]
    g, y, t = garganta(hz, r, .06, 1.25), np.zeros(n), np.linspace(0, N, n)
    for b in range(3):                                                    # la boca que cambia: mezcla de vocales vecinas, formante por formante
        for i, v in enumerate(V):
            w = np.clip(1 - np.abs(t - i), 0, 1)
            a, z = np.flatnonzero(w)[[0, -1]]
            y[a:z + 1] += (1., .55, .2)[b] * modos(g[a:z + 1] * w[a:z + 1], ((v[b], (7, 9, 10)[b], 1.),))
    s = .30 + .70 * np.abs(np.sin(np.pi * t)) ** .6                       # las consonantes cortan
    return y * s * borde(n, .08, .25)


def rezo():
    """Un rosario al otro lado de la pared: una mujer sola y la respuesta de todos. No se entiende ni una palabra; si uno se acerca, se callan."""
    r = np.random.default_rng(660)
    n = 36 * SR
    x = np.zeros(n)
    for c in range(4):
        t = c * 9.
        poner(x, frase(r, 188, 3.7), int((t + .1) * SR), 1.)
        for tono, v in ((104, .8), (117, .7), (176, .6), (196, .6), (214, .5), (231, .4)):
            poner(x, frase(r, tono * r.uniform(.98, 1.02), 4.3 + r.uniform(-.2, .2), 5.1), int((t + 4.1 + r.uniform(0, .16)) * SR), v * .62)
    f = np.fft.rfftfreq(n, 1 / SR)                                        # adobe de medio metro: pasa lo grave
    h = np.random.default_rng(661).normal(size=int(.7 * SR)) * np.exp(-np.arange(int(.7 * SR)) / SR * 7)
    X = np.fft.rfft(x)
    X = X * (1 + .9 * np.fft.rfft(h / np.sqrt((h ** 2).sum()), n))
    return np.fft.irfft(X / (1 + (f / 620) ** 4) ** .5 * (f > 70), n)


def hamaca():
    """Una hamaca que se mece sola: la soga se queja en cada punta."""
    n, r = 33 * SR, np.random.default_rng(680)
    x = np.zeros(n)
    for i in range(20):
        d = r.uniform(.42, .70)
        m = int(d * SR)
        a, b = (26, 60) if i % 2 else (34, 82)
        y = tirones(curva(m, ((0, a), (d * .5, b), (d, a * .7))) * r.uniform(.92, 1.08), r, .20)
        y = modos(y, ((240, 8, .8), (410, 10, 1.), (690, 12, .7), (1180, 14, .4), (1900, 14, .2))) * curva(m, ((0, 0), (d * .4, 1.), (d, 0)))
        poner(x, y, int((i * 1.65 + r.uniform(-.05, .05) + .1) * SR), r.uniform(.6, 1.) * (1. if i % 2 else .7))
    return x + .02 * x.std() * ruido(n, 80, 600, 681, .6)


def campana():
    """Una sola campanada, rajada, a una hora que no es."""
    n = int(7.5 * SR)
    t, x = np.arange(n) / SR, 0.
    for a, g, d in ((.5, .7, .38), (1, 1., .55), (1.19, .8, .7), (1.21, .6, .75), (1.51, .5, 1.1), (2.02, .7, 1.4), (2.68, .35, 2.4), (3.03, .3, 3.), (4.22, .2, 5.)):
        x = x + g * np.sin(2 * np.pi * 296 * a * t) * np.exp(-t * d)
    x = x + .3 * ruido(n, 600, 3000, 690) * np.exp(-t * 30)
    return lejos(x * np.minimum(t / .003, 1) * borde(n, .001, 1.5), 1500, 2.6, .7, ((.21, .30), (.44, .18)), 691)


# ---------------------------------------------------------------- el candil
def fosforo():
    """Raspa, agarra, y la llama se asienta."""
    n, r = int(1.25 * SR), np.random.default_rng(700)
    x = ruido(n, 1400, 9000, 701, .2) * curva(n, ((0, 0), (.02, .8), (.15, 1.), (.19, 0), (1.25, 0))) * lento(n, 160, 702, .3, 1.)
    x += 1.5 * ruido(n, 250, 5200, 703, .5) * curva(n, ((0, 0), (.17, 0), (.21, 1.), (.42, .35), (.8, .10), (1.25, 0)))
    for i in r.uniform(.2, .8, 14):
        m = int(.003 * SR)
        poner(x, r.normal(0, 1, m) * np.exp(-np.arange(m) / m * 4), int(i * SR), r.uniform(.3, 1.4))
    return x * borde(n)


def soplo():
    n = int(.62 * SR)
    return modos(ruido(n, 200, 6000, 710, .4), ((700, 2, 1.), (1700, 2, .8), (3200, 3, .3))) * curva(n, ((0, 0), (.06, 1.), (.30, .7), (.62, 0)))


def siseo():
    n = int(.9 * SR)
    return ruido(n, 2200, 11000, 720) * curva(n, ((0, 0), (.01, 1.), (.12, .5), (.9, 0))) * lento(n, 120, 721, .3, 1.)


VARIAS = dict(A_Chillido=(chillido, 4, -22), A_Cruje=(cruje, 4, -26), A_Golpe=(golpe, 4, -19), A_Cadena=(cadena, 3, -28), A_Casco=(casco, 6, -24), A_Bufido=(bufido, 3, -25), A_Perro=(perro, 4, -27),
              A_Aullido=(aullido, 2, -27), A_Pocoyo=(pocoyo, 3, -28), A_Perrozompopo=(perrozompopo, 3, -30), A_Techo=(techo, 3, -24))
TODOS = dict(A_Carreta=(rodar, -25), A_Perros=(perros_corte, -23), A_Ranas=(ranas, -28), A_Tejas=(tejas, -27), A_Rezo=(rezo, -26), A_Hamaca=(hamaca, -28), A_Campana=(campana, -26), A_Fosforo=(fosforo, -24), A_Soplo=(soplo, -27), A_Siseo=(siseo, -26),
             **{'%s_%d' % (n, k + 1): ((lambda f=f, k=k: f(k)), db) for n, (f, c, db) in VARIAS.items() for k in range(c)})
if __name__ == '__main__':
    arg = sys.argv[1:]
    if arg and not arg[0].startswith('A_'):
        D, arg = Path(arg[0]), arg[1:]
    else:
        from comun import Juego
        D = Juego().dir_importar / 'Sonidos'
    D.mkdir(parents=True, exist_ok=True)
    for k in [n for n in TODOS if not arg or any(n == a or n.startswith(a + '_') for a in arg)]:
        print(guardar(D, k, TODOS[k][0](), TODOS[k][1]))

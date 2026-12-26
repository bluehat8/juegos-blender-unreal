"""El andar de la carreta con sus bueyes: cada rueda sigue su huella, cae en los baches y la caja se tuerce; lo que va suelto llega tarde al golpe.
Lo usa juego_eventos.py en los CAMINO_ que llevan andar='carreta'. Cada ruido sale de algo que se mueve: la pezuña que apoya, la rueda que cae, el eje seco que chilla una vez por vuelta.
Etiquetas de las piezas: rueda:radio · floja:ciclos:x:z (se apoya ahí y se hamaca) · cuelga:ciclos:x:y:z (cadena) · los bueyes traen su animación (blender/cuadrupedo.py), que se mueve por distancia.
"""
import math
import random
import unreal
import juego_base as B

LARGO, TROCHA, RADIO = 3.42, 1.36, .62          # del eje al yugo, entre ruedas, radio de la rueda (m)
YUGO, SUBE = -.055, .012                         # el yugo va así de bajo y sube y baja dos veces por zancada, con la cruz de los bueyes
BUEYES = ((2.40, 0.), (2.40, .37))               # dónde van y cuánto se adelanta cada uno (igual que en pueblo.carreta)
FASES = (.25, .75, 0., .5)                       # cuándo apoya cada pata (igual que en cuadrupedo.py)
V, R, ML = unreal.Vector, unreal.Rotator, unreal.MathLibrary
frac = lambda x: x - math.floor(x)


class Resorte:
    """Algo suelto: persigue un ángulo, llega tarde y se pasa."""

    def __init__(self, hz, amor):
        self.w, self.a, self.x, self.v = 2 * math.pi * hz, amor, [0., 0.], [0., 0.]

    def paso(self, meta, dt):
        n = max(1, int(dt * self.w * 6) + 1)                                  # en trozos cortos: con un cuadro largo un resorte duro explota
        h = dt / n
        for _ in range(n):
            for i in (0, 1):
                self.v[i] += h * (self.w ** 2 * (meta[i] - self.x[i]) - 2 * self.a * self.w * self.v[i])
                self.x[i] += h * self.v[i]
        return self.x


class Andar:
    def __init__(self, camino):
        self.c, q = camino, camino.q
        self.v0, r = float(q.get('velocidad', .8)), random.Random(sum(map(ord, camino.nombre)) + int(q.get('semilla', 0)))
        self.baches, s = [], r.uniform(.9, 1.8)
        while s < camino.largo / 100 + 4.:
            self.baches.append((s, r.choice((-1, 1)), r.uniform(.022, .062) * float(q.get('baches', 1.)), r.uniform(.24, .40)))
            s += r.uniform(1.3, 3.3)
        self.zancada, self.tramos = 1., (40., 26., 100.)
        self.limpiar()

    def limpiar(self):
        self.v = self.ac = self.golpe = self.tg = 0.
        self.parar = self.reloj = None
        self.sueltas, self.pose, self.listo = {}, (0., 0., 0.), False
        self.anda, self.bufa, self.reg = False, 4., []

    # ------------------------------------------------ dónde está cada cosa
    def huella(self, m, lado):
        """Altura del suelo bajo una rueda en el metro m, más lo que la rueda tiene de ovalada."""
        z = .007 * math.sin(m * 2.3 + lado) + .004 * math.sin(m * 7.1 + 2.7 * lado) + .007 * math.sin(m / RADIO + (1.9 if lado > 0 else .3))
        for s, l, h, a in self.baches:
            d = (m - s) / a
            if -1. < d < 1.6:
                p = h * (1. if l == lado else .22)
                z -= p * (math.sin(math.pi * .5 * (1 + d)) ** 2 if d < 0 else math.cos(math.pi * .5 * d / 1.6) ** 2)   # cae de golpe y sale con esfuerzo
        return z

    def ritmo(self, m):
        """Los bueyes tiran dos veces por zancada, se clavan al salir de un bache y después dan el tirón."""
        k = 1. + .14 * math.cos(4 * math.pi * (m / self.zancada - .30))
        for s, l, h, a in self.baches:
            k *= 1. - min(.72, 11. * h) * math.exp(-((m - s - .30) / .19) ** 2) + min(.42, 6. * h) * math.exp(-((m - s - .78) / .20) ** 2)
        return k

    def detener(self, m):
        """El próximo comienzo de zancada donde alcanza a frenar: ahí las patas quedan bien puestas."""
        self.parar = math.ceil((m + .30) / self.zancada) * self.zancada

    def avanzar(self, m, dt, marcha):
        """Cuánto avanza en este cuadro (m). marcha: 1 anda, 0 se detiene."""
        if self.parar is not None:
            if marcha:
                # Antes de arrancar termina de mover la cabeza; después levanta el cuerpo y recién ahí tira.
                a, f, q = self.tramos
                if self.reloj is not None:
                    self.reloj = self.reloj + dt * 30 if self.reloj >= 0 else self.reloj
                    if self.reloj > a + f and (self.reloj - a - f) % q < dt * 45:
                        self.reloj = -(a + f)                                 # negativo: de vuelta
                    if self.reloj < 0:
                        self.reloj += dt * 34
                        if self.reloj >= -a:
                            self.parar = self.reloj = None
                else:
                    self.parar = None
                d = 0.
            else:
                d = max(0., self.parar - m)
                d = d if d < .004 else min(d, dt * min(self.v0 * self.ritmo(m), 2.4 * d + .02))
                if d < .004 and self.reloj is None:
                    self.reloj = self.tramos[0]
                elif self.reloj is not None:
                    self.reloj += dt * 30
        else:
            d = dt * min(self.v0 * self.ritmo(m), self.v + 1.1 * dt)          # arranca de a poco: pesa
        v = d / max(dt, 1e-4)
        self.ac += ((v - self.v) / max(dt, 1e-4) - self.ac) * min(1., 9. * dt)
        self.v = v
        return d

    def cuadro_buey(self, m):
        """En qué cuadro de la animación van los bueyes."""
        if self.reloj is None:
            return frac(m / self.zancada) * self.tramos[0]
        a, f, q = self.tramos
        r = abs(self.reloj)
        return r if r < a + f else a + f + (r - a - f) % q

    def mover(self, m, dt):
        """Pose de la caja: altura del eje (cm), rolido y cabeceo (grados, positivos: cae a la derecha y levanta la trompa)."""
        antes, zi, zd = m - self.v * dt, self.huella(m, 1), self.huella(m, -1)
        for s, l, h, a in self.baches:
            if antes < s <= m:
                self.golpe, self.tg = h / .05 * min(1.4, .4 + self.v / self.v0), 0.
                self.suena('Golpe', 4, min(1.3, 14. * h + .25), 0., lado=l)
                self.pendiente = self.reloj_(.10, 'Cadena', 3, .5 * self.golpe) + self.reloj_(.42, 'Cruje', 4, .8)
        self.tg += dt
        t = self.golpe * math.exp(-self.tg / .15)                              # la madera tiembla y se calla enseguida
        eje = (zi + zd) / 2 + .006 * t * math.sin(2 * math.pi * 8.5 * self.tg)
        rol = math.degrees(math.atan((zi - zd) / TROCHA)) + .7 * t * math.sin(2 * math.pi * 7.1 * self.tg + .6)
        cab = math.degrees(math.atan((YUGO + (SUBE * math.cos(4 * math.pi * (m / self.zancada - .06)) if self.reloj is None else 0.) - eje) / LARGO))
        self.pose = (eje * 100, rol, cab)
        return self.pose

    # ------------------------------------------------ piezas
    def pieza(self, a, o, r0, t, m, dt):
        """Dónde va una pieza respecto de la carreta: (lugar en cm, giro). o y r0: su lugar y su giro en reposo, vistos desde la carreta."""
        eje, rol, cab = self.pose
        c = ML.compose_rotators(R(roll=rol), R(pitch=cab))
        z0 = 62.                                                              # gira sobre el eje, no sobre el suelo
        if 'anim' in t:                                                       # los bueyes pisan el suelo, no la carreta
            return o, r0
        if t.get('rueda'):
            l = 1 if o.y < 0 else -1
            g = math.degrees(m / RADIO) % 360.
            r = ML.compose_rotators(ML.compose_rotators(r0, R(roll=2.1 * l)), R(pitch=-g))      # algo torcida en su eje: bambolea al girar
            p = V(o.x, o.y, o.z)
        else:
            p, r = o, r0
            f = t.get('floja') or t.get('cuelga')
            if f:
                n = [float(v) for v in f.split(':')]
                k = (t.get('floja') and 'f' or 'c') + '%.2f' % n[0]
                if k not in self.sueltas:
                    self.sueltas[k] = [Resorte(n[0], .20 if k[0] == 'f' else .07), -1.]
                s = self.sueltas[k]
                if s[1] != self.c.reloj:                                      # una vez por cuadro, aunque la compartan varias piezas
                    s[1] = self.c.reloj
                    s[0].paso((rol, cab + math.degrees(self.ac / 9.8)) if k[0] == 'f' else (0., math.degrees(self.ac / 9.8)), dt)
                if k[0] == 'f':
                    e, w = V(n[1] * 100, 0., n[2] * 100), 1.5                  # el cuerpo exagera un poco lo que hace la caja
                else:
                    e, w = V(n[1] * 100, -n[2] * 100, n[3] * 100), 1.
                h = ML.compose_rotators(R(roll=w * (s[0].x[0] - rol)), R(pitch=w * (s[0].x[1] - cab)))
                p = e + ML.greater_greater_vector_rotator(p - e, h)
                r = ML.compose_rotators(r, h)
        p = ML.greater_greater_vector_rotator(p - V(0, 0, z0), c) + V(0, 0, z0 + eje)
        return p, ML.compose_rotators(r, c)

    # ------------------------------------------------ ruidos
    pendiente = ()

    def reloj_(self, espera, *q):
        return ((espera, *q),)

    def suena(self, que, cuantos, vol, x, lado=0, tono=1.):
        """Un golpe suelto, en su sitio: x metros por delante del eje."""
        p, h = self.c.sitio(x, lado * TROCHA / 2)
        n = random.choice([i for i in range(1, cuantos + 1) if (que, i) != getattr(self, 'ultimo', None)])
        self.ultimo = (que, n)
        B.sonar_en(self.c.mundo, 'A_%s_%d' % (que, n), p, min(1.5, vol) * float(self.c.q.get('volumen', 1.)), tono * random.uniform(.94, 1.06))
        self.reg = self.reg[-299:] + [(round(self.c.reloj, 3), que, n)]

    def ruidos(self, antes, m, dt):
        Q = []
        for e, *q in self.pendiente:
            e -= dt
            if e <= 0:
                self.suena(q[0], q[1], q[2], .2)
            else:
                Q.append((e, *q))
        self.pendiente = tuple(Q)
        if m <= antes:
            return
        k = min(1.2, self.v / self.v0)
        for x, f in BUEYES:
            for i, g in enumerate(FASES):
                a, b = antes / self.zancada + f - g, m / self.zancada + f - g
                if math.floor(b) > math.floor(a):
                    self.suena('Casco', 6, (.42 if i < 2 else .32) * (.7 + .3 * k) * (1.35 if (f, i) == (0., 0) else 1.), x + (.5 if i < 2 else -.8), 0)     # el que renguea carga la sana
        for l, g in ((1, .15), (-1, .62)):
            a, b = antes / (2 * math.pi * RADIO) + g, m / (2 * math.pi * RADIO) + g
            if math.floor(b) > math.floor(a):
                self.suena('Chillido', 4, .75 * k, 0., l, .86 + .18 * k)
        self.bufa -= dt
        if self.bufa <= 0.:
            self.bufa = random.uniform(6., 13.)
            self.suena('Bufido', 3, .55, 3.7)

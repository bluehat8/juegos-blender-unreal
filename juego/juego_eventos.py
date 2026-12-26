"""Cosas que pasan: eventos por zona y cosas que recorren un camino con su sonido pegado. Se marcan en Blender (ver exportar.py) y llegan por juego_datos.json.

  CAMINO_x (curva)   velocidad (m/s), arranca («solo» o el nombre de un evento o de «fin:Otro»), espera (s), aparece (oculto hasta arrancar),
                     al_final: queda, desaparece, vuelve (empieza de nuevo a los «cada» segundos)
  EVENTO_x (cubo)    al entrar el jugador: apaga, enciende (sonidos), suena (una vez), muestra, oculta (grupos). «espera», «funde» (s),
                     «tras»: solo si ya pasó ese otro; «una_vez»; «al_salir»: se dispara al irse, no al llegar
Etiquetas de las piezas: recorre:x · rueda:radio (gira al andar) · paso:grados:fase:zancada (pata que se balancea desde su origen) · grupo:x · oculto
"""
import math
import unreal
import juego_base as B

E = dict(w=None, t=0., reloj=0., cam={}, ev={}, hechos=[], cola=[], son={}, vistos={})
V, R, ML = unreal.Vector, unreal.Rotator, unreal.MathLibrary
lista = lambda v: [t.strip() for t in v.split(',') if t.strip()] if isinstance(v, str) else list(v or [])


class Camino:
    def __init__(self, nombre, q):
        self.q, self.nombre, self.piezas, self.estado, self.s = q, nombre, {}, 'quieto', 0.
        self.P = [V(p[0] * 100, -p[1] * 100, p[2] * 100) for p in q['puntos']]
        self.D = [0.]
        for a, b in zip(self.P, self.P[1:]):
            self.D.append(self.D[-1] + (b - a).length())
        self.largo = self.D[-1]
        self.p0, self.h0 = self.en(0.), self.rumbo(0.)

    def en(self, s):
        s = min(max(s, 0.), self.largo)
        i = next((i for i in range(1, len(self.D)) if self.D[i] >= s), len(self.D) - 1)
        k = (s - self.D[i - 1]) / max(self.D[i] - self.D[i - 1], 1e-3)
        return self.P[i - 1] + (self.P[i] - self.P[i - 1]) * k

    def rumbo(self, s):
        a, b = self.en(s - 60.), self.en(s + 60.)
        return math.degrees(math.atan2(b.y - a.y, b.x - a.x))

    def visible(self):
        return not (self.estado == 'quieto' and self.q.get('aparece') or self.estado == 'fin' and self.q.get('al_final', 'queda') != 'queda')

    def sumar(self, a, t):
        # Un mapa que se descarga y vuelve trae la pieza en su lugar de origen: por eso alcanza con anotar dónde estaba al encontrarla.
        n = [float(v) for v in t['paso'].split(':')] if isinstance(t.get('paso'), str) else None
        self.piezas[a.get_path_name()] = (a, a.get_actor_location() - self.p0, a.get_actor_rotation(), float(t.get('rueda', 0)) * 100, n)
        ver(a, self.visible())
        c = a.get_component_by_class(unreal.AudioComponent)
        if c and self.estado == 'anda':
            c.fade_in(1.5)
        elif c and not self.visible():
            c.stop()

    def arrancar(self):
        self.estado, self.s = 'anda', 0.
        for a, *_ in self.piezas.values():
            ver(a, True)
            c = a.get_component_by_class(unreal.AudioComponent)
            if c:
                c.fade_in(float(self.q.get('funde', 2.)))

    def cuadro(self, dt):
        self.s += float(self.q.get('velocidad', .8)) * 100 * dt
        s = min(self.s, self.largo)
        p, g = self.en(s), self.rumbo(s) - self.h0
        k, h = math.radians(g), math.radians(self.h0)
        # Traqueteo: ruedas viejas sobre tierra. Va con la distancia, no con el tiempo, así al frenar se queda quieto.
        m, traq = s / 100, float(self.q.get('traqueteo', 1.))
        dz, rolido = traq * (.9 * math.sin(m * 5.1) + .6 * math.sin(m * 8.7 + 1.)), traq * (.5 * math.sin(m * 3.3) + .35 * math.sin(m * 7.9 + 2.))
        lado = V(-math.sin(h), math.cos(h), 0.)
        giro = ML.compose_rotators(ML.rotator_from_axis_and_angle(V(math.cos(h), math.sin(h), 0.), rolido), R(0, 0, g))
        for a, o, r0, rueda, paso in self.piezas.values():
            a.set_actor_location(V(p.x + o.x * math.cos(k) - o.y * math.sin(k), p.y + o.x * math.sin(k) + o.y * math.cos(k), p.z + o.z + dz), False, True)
            ang = math.degrees(s / rueda) % 360 if rueda else paso[0] * math.sin(2 * math.pi * (m / (paso[2] if len(paso) > 2 else 1.1) + paso[1])) if paso else 0.
            a.set_actor_rotation(ML.compose_rotators(ML.compose_rotators(r0, ML.rotator_from_axis_and_angle(lado, ang)) if ang else r0, giro), True)
        if self.s >= self.largo:
            self.terminar()

    def terminar(self):
        self.estado = 'fin'
        for a, *_ in self.piezas.values():
            ver(a, self.visible())
            c = a.get_component_by_class(unreal.AudioComponent)
            if c:
                c.fade_out(float(self.q.get('funde', 2.)), 0.)
        disparo('fin:' + self.nombre)
        if self.q.get('al_final') == 'vuelve':
            E['cola'].append((E['reloj'] + float(self.q.get('cada', 40.)), self.arrancar))


def ver(a, si):
    if a.get_editor_property('hidden') == si:
        a.set_actor_hidden_in_game(not si)
        a.set_actor_enable_collision(si)


def disparo(nombre):
    """Algo pasó: arranca lo que lo estaba esperando."""
    E['hechos'].append(nombre)
    for c in E['cam'].values():
        if c.estado != 'anda' and nombre in lista(c.q.get('arranca')):
            E['cola'].append((E['reloj'] + float(c.q.get('espera', 0.)), c.arrancar))


def hacer(n, q):
    f = float(q.get('funde', .6))
    for s in lista(q.get('apaga')):
        for c in E['son'].get(s, []):
            c.fade_out(f, 0.)
    for s in lista(q.get('enciende')):
        for c in E['son'].get(s, []):
            c.fade_in(f)
    for s in lista(q.get('suena')):
        B.sonar(E['w'], s, float(q.get('volumen', 1.)))
    for clave, si in (('muestra', True), ('oculta', False)):
        for g in lista(q.get(clave)):
            E['vistos'][g] = si
            for a in unreal.GameplayStatics.get_all_actors_with_tag(E['w'], 'grupo:' + g):
                ver(a, si)
    disparo(n)


def buscar(w):
    G = unreal.GameplayStatics
    for n, c in E['cam'].items():
        c.piezas = {k: p for k, p in c.piezas.items() if unreal.SystemLibrary.is_valid(p[0])}
        for a in G.get_all_actors_with_tag(w, 'recorre:' + n):
            if a.get_path_name() not in c.piezas:
                c.sumar(a, B.etiquetas(a))
    E['son'] = {}
    for a in G.get_all_actors_of_class(w, unreal.AmbientSound):
        t = B.etiquetas(a).get('sonido')
        if t:
            E['son'].setdefault(t, []).append(a.get_component_by_class(unreal.AudioComponent))
    for a in G.get_all_actors_with_tag(w, 'oculto'):
        g = B.etiquetas(a).get('grupo')
        ver(a, E['vistos'].get(g, False))


def cuadro(dt):
    w = B.mundo()
    if not w:
        E['w'] = None
        return
    if E['w'] is not w:
        q = B.del_mapa(w)
        E.update(w=w, t=0., reloj=0., hechos=[], cola=[], vistos={}, son={}, cam={n: Camino(n, c) for n, c in (q.get('caminos') or {}).items()},
                 ev={n: dict(e, dentro=False, listo=False) for n, e in (q.get('eventos') or {}).items()})
        disparo('solo')
    if not E['cam'] and not E['ev']:
        return
    E['reloj'] += dt
    E['t'] -= dt
    if E['t'] <= 0:
        E['t'] = 1.
        buscar(w)
    ya = [f for t, f in E['cola'] if t <= E['reloj']]
    E['cola'] = [q for q in E['cola'] if q[0] > E['reloj']]
    for f in ya:
        f()
    for c in E['cam'].values():
        if c.estado == 'anda':
            c.cuadro(dt)
    c, _ = B.jugador(w)
    if not c:
        return
    p = c.get_actor_location()
    x, y, z = p.x / 100, -p.y / 100, p.z / 100
    for n, q in E['ev'].items():
        b = q['caja']
        d = b[0] <= x <= b[1] and b[2] <= y <= b[3] and b[4] <= z <= b[5]
        toca = q['dentro'] and not d if q.get('al_salir') else d and not q['dentro']
        if d and q.get('tras') and q['tras'] not in E['hechos']:
            continue                    # todavía no: se vuelve a mirar mientras siga adentro
        q['dentro'] = d
        if toca and not (q['listo'] and q.get('una_vez', True)):
            q['listo'] = True
            E['cola'].append((E['reloj'] + float(q.get('espera', 0.)), lambda n=n, q=q: hacer(n, q)))


def al_fallar():
    E.update(t=0., son={})
    for c in E['cam'].values():
        c.piezas = {}


def iniciar():
    B.enganchar('eventos', cuadro, al_fallar)

"""Cosas que pasan: eventos por zona y cosas que recorren un camino con su sonido pegado. Se marcan en Blender (ver exportar.py) y llegan por juego_datos.json.

  CAMINO_x (curva)   velocidad (m/s), arranca («solo» o el nombre de un evento o de «fin:Otro»), espera (s), aparece (oculto hasta arrancar),
                     al_final: queda, desaparece, vuelve (empieza de nuevo a los «cada» segundos)
                     para (m): ahí se detiene «pausa» segundos, calla y la pieza «gesto:capucha» gira hacia el jugador hasta «mira» grados
                     revela («linterna»): si en esa pausa la alumbran, cae la capucha, se ve la pieza «gesto:cabeza», la linterna se muere y todo termina
  EVENTO_x (cubo)    al entrar el jugador: apaga, enciende (sonidos), suena (una vez; «desde»: [x, y, z]), muestra, oculta (grupos). «espera», «funde» (s),
                     calla / vuelve «noche»: se callan o vuelven las voces de juego_noche.py · «tras»: solo si ya pasó ese otro; «una_vez»; «al_salir»: se dispara al irse, no al llegar
                     andar="carreta": ruedas que siguen la huella y caen en los baches, bueyes con esqueleto y ruidos atados al movimiento (juego_carreta.py)
Etiquetas de las piezas: recorre:x · rueda:radio (gira al andar) · paso:grados:fase:zancada (pata que se balancea desde su origen) · gesto:capucha o gesto:cabeza · grupo:x · oculto
"""
import math
import unreal
import juego_base as B
import juego_carreta
import juego_noche

L = B.luz_de_mano()
E = dict(w=None, t=0., reloj=0., cam={}, ev={}, hechos=[], cola=[], son={}, vistos={}, zoom=1., fov=None)
V, R, ML = unreal.Vector, unreal.Rotator, unreal.MathLibrary
lista = lambda v: [t.strip() for t in v.split(',') if t.strip()] if isinstance(v, str) else list(v or [])


class Camino:
    def __init__(self, nombre, q):
        self.q, self.nombre, self.piezas, self.estado, self.s = q, nombre, {}, 'quieto', 0.
        self.luces, self.brillo = {}, 1.
        self.P = [V(p[0] * 100, -p[1] * 100, p[2] * 100) for p in q['puntos']]
        self.D = [0.]
        for a, b in zip(self.P, self.P[1:]):
            self.D.append(self.D[-1] + (b - a).length())
        self.largo = self.D[-1]
        self.andar, self.reloj, self.mundo, self.volumen = juego_carreta.Andar(self) if q.get('andar') == 'carreta' else None, 0., None, {}
        self.p0, self.h0 = self.en(0.), self.rumbo(0.)
        self.quieta()

    def quieta(self):
        self.fase, self.t, self.marcha, self.cuello, self.caida, self.vista = None, 0., 1., [0., 0.], 0., 0.
        self.alumbrar(1.)
        if self.andar:
            self.andar.limpiar()

    def alumbrar(self, k):
        """Las luces que viajan con él, de 0 a 1 de lo que tenían."""
        if k != self.brillo:
            self.brillo = k
            for l, i in self.luces.values():
                l.set_intensity(i * k)

    def en(self, s):
        s = min(max(s, 0.), self.largo)
        i = next((i for i in range(1, len(self.D)) if self.D[i] >= s), len(self.D) - 1)
        k = (s - self.D[i - 1]) / max(self.D[i] - self.D[i - 1], 1e-3)
        return self.P[i - 1] + (self.P[i] - self.P[i - 1]) * k

    def rumbo(self, s):
        a, b = self.en(s - 60.), self.en(s + 60.)
        return math.degrees(math.atan2(b.y - a.y, b.x - a.x))

    def sitio(self, x, y=0.):
        """Un punto x metros por delante y y a la izquierda, a la altura del eje; y hacia dónde va."""
        s = min(self.s, self.largo)
        p, h = self.en(s), self.rumbo(s)
        k = math.radians(h)
        return p + V(100 * (x * math.cos(k) + y * math.sin(k)), 100 * (x * math.sin(k) - y * math.cos(k)), 60.), h

    def visible(self):
        return not (self.estado == 'quieto' and self.q.get('aparece') or self.estado == 'fin' and self.q.get('al_final', 'queda') != 'queda')

    def sumar(self, a, t):
        # Un mapa que se descarga y vuelve trae la pieza en su lugar de origen: por eso alcanza con anotar dónde estaba al encontrarla.
        n = [float(v) for v in t['paso'].split(':')] if isinstance(t.get('paso'), str) else None
        o, r = a.get_actor_location() - self.p0, a.get_actor_rotation()
        if self.andar:                                                  # visto desde la carreta, que mira hacia +X
            o, r = ML.greater_greater_vector_rotator(o, R(yaw=-self.h0)), ML.compose_rotators(r, R(yaw=-self.h0))
            k = a.get_component_by_class(unreal.SkeletalMeshComponent)
            if k:
                f = [float(v) for v in t['anim'].split(':')]
                self.andar.tramos, self.andar.zancada = tuple(f[:3]), f[3]
                k.stop()
        self.piezas[a.get_path_name()] = (a, o, r, float(t.get('rueda', 0)) * 100, n, t.get('gesto'))
        self.volumen[a.get_path_name()] = t
        ver(a, self.visible() and (t.get('gesto') != 'cabeza' or self.fase == 'cara'))
        l = a.get_component_by_class(unreal.LightComponent)
        if l and a.get_path_name() not in self.luces:
            self.luces[a.get_path_name()] = (l, l.get_editor_property('intensity'))
        c = a.get_component_by_class(unreal.AudioComponent)
        if c and self.estado == 'anda':
            c.fade_in(1.5)
        elif c and not self.visible():
            c.stop()

    def arrancar(self):
        self.estado, self.s = 'anda', 0.
        self.quieta()
        for a, *_, gesto in self.piezas.values():
            ver(a, gesto != 'cabeza')
        self.voz(True, float(self.q.get('funde', 2.)))

    def voz(self, si, funde):
        for a, *_ in self.piezas.values():
            c = a.get_component_by_class(unreal.AudioComponent)
            if c:
                c.fade_in(funde) if si else c.fade_out(funde, 0.)

    def cara(self):
        """Dónde está lo que gira: la pieza del manto, a la altura de los ojos."""
        a = next((p[0] for p in self.piezas.values() if p[5] == 'capucha'), None)
        return a and a.get_actor_location() + V(0, 0, 12.)

    def alumbrada(self, p):
        """¿El jugador le está apuntando con la linterna prendida, cerca y sin nada en el medio?"""
        c, pc = B.jugador(E['w'])
        if not c or L.E['fuerza'] < .5:
            return False
        o, f = pc.player_camera_manager.get_camera_location(), pc.get_control_rotation().get_forward_vector()
        d = p - o
        n = d.length()
        return n < L.ALCANCE[0] and (d.x * f.x + d.y * f.y + d.z * f.z) / max(n, 1.) > L.ALCANCE[1] and not B.rayo(E['w'], c, o, p)

    def parada(self, dt, g):
        """Se frena, se calla y mira. Si la alumbran, se deja ver."""
        self.t += dt
        p, (c, _) = self.cara(), B.jugador(E['w'])
        sigue = self.fase == 'sigue'
        self.marcha += ((1. if sigue else 0.) - self.marcha) * (1. - math.exp(-2.6 * dt))
        if self.andar and self.t <= dt and self.fase == 'para':
            self.andar.detener(self.s / 100)
        if p and c:
            o = c.get_actor_location() + V(0, 0, 60.) - p
            m, k = float(self.q.get('mira', 80.)), (0., 0.)
            v = (math.degrees(math.atan2(o.y, o.x)) - self.h0 - g + 180.) % 360. - 180.
            frente = abs(v - self.cuello[0]) < 15.                     # si uno está detrás, el cuello no llega: alumbrarle la nuca no revela nada
            if not sigue and (self.t > 1.3 or self.fase == 'cara'):     # primero el silencio; después, la cabeza
                k = (max(-m, min(m, v)), max(-25., min(25., math.degrees(math.atan2(o.z, math.hypot(o.x, o.y))))))
            for i in (0, 1):
                self.cuello[i] += max(-38. * dt, min(38. * dt, (k[i] - self.cuello[i]) * min(1., 3. * dt)))      # despacio: nunca de golpe
        if self.fase == 'para':
            self.vista = self.vista + dt if self.q.get('revela') and p and c and frente and self.t > 1.3 and self.alumbrada(p) else 0.
            if self.vista > .3:
                self.fase, self.t = 'cara', 0.
                for a, *_, gesto in self.piezas.values():
                    if gesto == 'cabeza':
                        ver(a, True)
                B.sonar(E['w'], 'A_Revela')
                disparo('cara:' + self.nombre)
            elif self.t > float(self.q.get('pausa', 7.)):
                self.fase = 'sigue'
                self.voz(True, 1.5)
        elif self.fase == 'cara':
            self.caida = min(1., self.caida + dt / .42)
            self.alumbrar(max(.03, 1. - self.t / .5) if self.t >= 0. else .03)      # todo se apaga menos la linterna: la cara sale de lo negro
            if p and c and self.t < 2.:                                 # el haz se cierra sobre la cara y no la quema, esté cerca o lejos
                L.cerrar(.40, max(.03, min(1., ((c.get_actor_location() - p).length() / 800.) ** 2 * float(self.q.get('luz', .24)))))
            E['zoom'] = .46 if self.t < 2. else 1.                      # la vista se cierra sobre ella; vuelve cuando ya no se ve nada
            if self.t > 1.5 and self.vista:
                self.vista = 0.
                L.morir(float(self.q.get('oscuro', 4.5)))
            if self.t > 2.6:                                            # ya no se ve nada: cuando vuelve la luz, no está
                self.s = self.largo

    def cuadro(self, dt):
        antes, alto = self.s, float(self.q.get('para', 0.)) * 100
        self.reloj, self.mundo = E['reloj'], E['w']
        if self.andar:
            self.s += 100 * self.andar.avanzar(antes / 100, dt, not self.fase or self.fase == 'sigue')
        else:
            self.s += float(self.q.get('velocidad', .8)) * 100 * dt * self.marcha
        if alto and not self.fase and antes < alto <= self.s:
            self.fase, self.t = 'para', 0.
            self.voz(False, .5)
        s = min(self.s, self.largo)
        p, g = self.en(s), self.rumbo(s) - self.h0
        if self.fase:
            self.parada(dt, g)
        if self.andar:
            self.con_peso(antes / 100, s / 100, p, dt)
            if self.s >= self.largo:
                self.terminar()
            return
        k, h = math.radians(g), math.radians(self.h0)
        # Traqueteo: ruedas viejas sobre tierra. Va con la distancia, no con el tiempo, así al frenar se queda quieto.
        m, traq = s / 100, float(self.q.get('traqueteo', 1.))
        dz, rolido = traq * (.9 * math.sin(m * 5.1) + .6 * math.sin(m * 8.7 + 1.)), traq * (.5 * math.sin(m * 3.3) + .35 * math.sin(m * 7.9 + 2.))
        lado = V(-math.sin(h), math.cos(h), 0.)
        giro = ML.compose_rotators(ML.rotator_from_axis_and_angle(V(math.cos(h), math.sin(h), 0.), rolido), R(0, 0, g))
        for a, o, r0, rueda, paso, gesto in self.piezas.values():
            if gesto and self.fase:                                     # gira sobre el cuello; la capucha además cae hacia la espalda
                e = self.caida ** 1.6 if gesto == 'capucha' else 0.
                r0 = ML.compose_rotators(R(0., self.cuello[1] + 118. * e, self.cuello[0]), r0)
                a.set_actor_scale3d(V(1., 1. - .25 * e, 1. - .55 * e))
            q = -17. * self.caida if gesto == 'capucha' else 0.         # al caer se corre hacia la espalda y baja
            a.set_actor_location(V(p.x + o.x * math.cos(k) - o.y * math.sin(k) + q * math.cos(h + k), p.y + o.x * math.sin(k) + o.y * math.cos(k) + q * math.sin(h + k), p.z + o.z + dz + .8 * q), False, True)
            ang = math.degrees(s / rueda) % 360 if rueda else paso[0] * math.sin(2 * math.pi * (m / (paso[2] if len(paso) > 2 else 1.1) + paso[1])) if paso else 0.
            a.set_actor_rotation(ML.compose_rotators(ML.compose_rotators(r0, ML.rotator_from_axis_and_angle(lado, ang)) if ang else r0, giro), True)
        if self.s >= self.largo:
            self.terminar()

    def con_peso(self, antes, m, p, dt):
        A, h = self.andar, R(yaw=self.rumbo(m * 100))
        A.mover(m, dt)
        A.ruidos(antes, m, dt)
        for n, (a, o, r0, _, _, gesto) in self.piezas.items():
            t = self.volumen[n]
            if gesto and self.fase:
                e = self.caida ** 1.6 if gesto == 'capucha' else 0.
                r0 = ML.compose_rotators(R(0., self.cuello[1] + 118. * e, self.cuello[0]), r0)
                a.set_actor_scale3d(V(1., 1. - .25 * e, 1. - .55 * e))
                if gesto == 'capucha':
                    o = o + V(-17. * self.caida, 0., -13.6 * self.caida)
            q, r = A.pieza(a, o, r0, t, m, dt)
            a.set_actor_location(p + ML.greater_greater_vector_rotator(q, h), False, True)
            a.set_actor_rotation(ML.compose_rotators(r, h), True)
            if 'anim' in t:
                a.get_component_by_class(unreal.SkeletalMeshComponent).set_position(A.cuadro_buey(m) / 30., False)
            elif 'sonido' in t:
                a.get_component_by_class(unreal.AudioComponent).set_volume_multiplier(float(t.get('vol', 1.)) * (.12 + .88 * min(1.2, A.v / A.v0)))

    def terminar(self):
        self.estado, E['zoom'] = 'fin', 1.
        L.cerrar()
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
    if q.get('calla') or q.get('vuelve'):
        juego_noche.callar(bool(q.get('calla')))
    for s in lista(q.get('suena')):
        d = q.get('desde')                          # de un lugar, con su distancia; si no, en la cabeza del jugador
        if d:
            B.sonar_en(E['w'], s, V(d[0] * 100, -d[1] * 100, d[2] * 100), float(q.get('volumen', 1.)), 1., 'Lejos')
        else:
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
        c.luces = {k: l for k, l in c.luces.items() if k in c.piezas}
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
        E.update(w=w, t=0., reloj=0., zoom=1., fov=None, hechos=[], cola=[], vistos={}, son={}, cam={n: Camino(n, c) for n, c in (q.get('caminos') or {}).items()},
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
    if E['zoom'] != 1. or E['fov']:
        k = c.get_component_by_class(unreal.CameraComponent)
        if k:
            E['fov'] = E['fov'] or [k.get_editor_property('field_of_view'), 1.]
            f = E['fov']
            f[1] += (E['zoom'] - f[1]) * (1. - math.exp(-3.4 * dt))
            k.set_field_of_view(f[0] * f[1])
            if E['zoom'] == 1. and f[1] > .998:
                k.set_field_of_view(f[0])
                E['fov'] = None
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
        c.piezas, c.luces = {}, {}


def iniciar():
    B.enganchar('eventos', cuadro, al_fallar)

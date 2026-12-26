"""Lo que se oye de noche y no está a la vista. No es un fondo que se repite: cada cosa suena de vez en cuando, desde su lugar, y reacciona a lo que pasa.

  VOZ_x (cubo en Blender)   suena: el sonido, con sus variantes (A_Perro → A_Perro_1, _2…); sale de un punto al azar dentro del cubo
                            cada: «mínimo máximo» segundos · volumen · alcance: Suelto (45 m) o Lejos (160 m)
                            cerca: no suena si el jugador está a menos de tantos metros (nadie ladra en la oreja)
                            sigue: en vez de al azar, el punto del cubo más cercano al jugador: algo que lo acompaña
                            atras: solo si ese punto queda a su espalda · veces: cuántas en toda la partida · tras: solo después de ese evento
  calla en un SONIDO_x      metros: si el jugador se arrima a menos de eso, se corta en seco, y tarda en volver (el rezo detrás de la pared)
  calla en un EVENTO_x      «noche»: se callan todas las voces, hasta un evento con vuelve='noche'
"""
import math
import random
import unreal
import juego_base as B

E = dict(w=None, t=0., reloj=0., voces=[], tapados=[], muda=False, reg=[])
V = unreal.Vector


def callar(si):
    E['muda'] = si
    if not si:                                      # vuelven de a poco, no todas juntas
        for q in E['voces']:
            q['falta'] = random.uniform(6., 25.)


def buscar(w):
    E['tapados'] = [q for q in E['tapados'] if unreal.SystemLibrary.is_valid(q['a'])]
    ya = {q['a'].get_path_name() for q in E['tapados']}
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.AmbientSound):
        t = B.etiquetas(a).get('calla')
        if t and a.get_path_name() not in ya:
            c = a.get_component_by_class(unreal.AudioComponent)
            E['tapados'].append(dict(a=a, c=c, r=float(t) * 100, medio=c.get_editor_property('attenuation_overrides').get_editor_property('attenuation_shape_extents'), k=1., espera=0.))


def punto(q, o):
    b = q['caja']
    if q.get('sigue'):
        x, y, z = (min(max(v, b[i]), b[i + 1]) for v, i in ((o.x / 100, 0), (-o.y / 100, 2), (o.z / 100, 4)))
        x, y = min(max(x + random.uniform(-1.5, 1.5), b[0]), b[1]), min(max(y + random.uniform(-1.5, 1.5), b[2]), b[3])
    else:
        x, y, z = (random.uniform(b[i], b[i + 1]) for i in (0, 2, 4))
    return V(x * 100, -y * 100, z * 100)


def cuadro(dt):
    w = B.mundo()
    if not w:
        E['w'] = None
        return
    if E['w'] is not w:
        E.update(w=w, t=0., reloj=0., tapados=[], muda=False, reg=[], voces=[dict(v, falta=0., van=0) for v in (B.del_mapa(w).get('voces') or [])])
        for q in E['voces']:
            a, b = plazo(q)
            q['falta'] = random.uniform(.15 * a, b)
    c, pc = B.jugador(w)
    if not c or not pc:
        return
    E['reloj'] += dt
    E['t'] -= dt
    if E['t'] <= 0:
        E['t'] = 1.
        buscar(w)
    o, f = pc.player_camera_manager.get_camera_location(), pc.get_control_rotation().get_forward_vector()
    for q in E['tapados']:
        p, m = q['a'].get_actor_location(), q['medio']
        d = math.sqrt(sum(max(0., abs(u - v) - r) ** 2 for u, v, r in ((o.x, p.x, m.x), (o.y, p.y, m.y))))
        q['espera'] = 14. if d < q['r'] else max(0., q['espera'] - dt)
        k = 0. if q['espera'] else 1.
        if k != q['k']:                             # se corta de golpe y vuelve despacio
            q['k'] = max(k, q['k'] - dt / .12) if k < q['k'] else min(k, q['k'] + dt / 9.)
            q['c'].set_volume_multiplier(max(.0001, q['k']) * float(B.etiquetas(q['a']).get('vol', 1.)))
    if E['muda']:
        return
    import juego_eventos
    for q in E['voces']:
        if q.get('tras') and q['tras'] not in juego_eventos.E['hechos'] or q['van'] >= int(q.get('veces', 10 ** 6)):
            continue
        q['falta'] -= dt
        if q['falta'] > 0:
            continue
        p = punto(q, o)
        d = p - o
        if math.hypot(d.x, d.y) < 100 * float(q.get('cerca', 0.)) or d.length() > 100 * float(q.get('lejos', 400.)) or q.get('atras') and d.x * f.x + d.y * f.y > 0:
            q['falta'] = 1.5
            continue
        q['falta'], q['van'] = random.uniform(*plazo(q)), q['van'] + 1
        N = [i for i in range(1, 9) if B.recurso('Sonidos/%s_%d' % (q['suena'], i))]
        i = random.choice([i for i in N if i != q.get('ultimo')] or N or [0])
        q['ultimo'] = i
        B.sonar_en(w, q['suena'] + ('_%d' % i if i else ''), p, float(q.get('volumen', 1.)) * random.uniform(.75, 1.), random.uniform(.95, 1.05), q.get('alcance', 'Lejos'))
        E['reg'] = E['reg'][-199:] + [(round(E['reloj'], 2), q['suena'], i, round(d.length() / 100, 1))]


def plazo(q):
    a, *b = [float(v) for v in str(q.get('cada', '20 60')).split()]
    return a, b[0] if b else a


def iniciar():
    B.enganchar('noche', cuadro, lambda: E.update(w=None))

"""Clima y objetos que reaccionan. Todo se marca con etiquetas en los actores; las zonas están en juego_datos.json.
  neblina              la única niebla del juego: toma de a poco los valores de la zona donde está la cámara (Unreal dibuja una sola a la vez)
  lampara_falla        una luz o una malla emisiva con el contacto flojo: baja y vuelve de a ratos
  llama                una luz de candil, fogata u ocote: tiembla apenas
  silueta              figura que desaparece al acercarse; «cerca:m» y «lejos:m» cambian las distancias (17 y 34)
  puerta:ángulo:radio  gira sobre su origen cuando el jugador está a menos de «radio» metros
Seguridad: ninguna luz pasa de tres bajadas por segundo (más puede provocar crisis en personas con epilepsia).
"""
import math
import random
import unreal
import juego_base as B

BASE = dict(den=.02, alt=.05, color=(.05, .05, .06), desde=200., vol=0., albedo=(1., 1., 1.), ext=1., corte=0., cielo=1.)
ZONAS, GENERAL = [], dict(BASE)
E = dict(w=None, t=0., fog=None, act=None, sil=[], hojas=[], ang={}, luces=[], cielos={}, reloj=0.)
F = dict(t=0., v=1., meta=1., n=0)


def leer(w):
    limpio = lambda z: {k: tuple(v) if isinstance(v, list) else v for k, v in z.items() if k in BASE}
    q = B.del_mapa(w)
    GENERAL.update({**BASE, **limpio(q.get('niebla') or {})})
    ZONAS[:] = [(z['cajas'], {**GENERAL, **limpio(z)}) for z in q.get('zonas', [])]


def aplicar(c, q):
    c.set_fog_density(q['den'])
    c.set_fog_height_falloff(q['alt'])
    c.set_start_distance(q['desde'])
    getattr(c, 'set_fog_inscattering_color', getattr(c, 'set_fog_inscattering_luminance', None))(unreal.LinearColor(*q['color'], 1.))
    c.set_fog_cutoff_distance(q['corte'])
    v = q['vol'] > .02
    if c.get_editor_property('enable_volumetric_fog') != v:
        c.set_volumetric_fog(v)
    if v:
        c.set_volumetric_fog_albedo(unreal.Color(r=int(q['albedo'][0] * 255), g=int(q['albedo'][1] * 255), b=int(q['albedo'][2] * 255), a=255))
        c.set_volumetric_fog_extinction_scale(q['ext'] * q['vol'])
        c.set_volumetric_fog_distance(5000.)
        c.set_volumetric_fog_scattering_distribution(.35)


def buscar(w):
    G = unreal.GameplayStatics
    nieblas = list(G.get_all_actors_of_class(w, unreal.ExponentialHeightFog))
    mia = next((a for a in nieblas if a.actor_has_tag('neblina')), None)
    E['fog'] = mia.get_component_by_class(unreal.ExponentialHeightFogComponent) if mia else None
    if mia:
        for a in nieblas:
            if a is not mia and not a.actor_has_tag('neblina'):
                a.get_component_by_class(unreal.ExponentialHeightFogComponent).set_visibility(False)
    E['sil'] = [(a, float(t.get('cerca', 17)), float(t.get('lejos', 34))) for a in G.get_all_actors_with_tag(w, 'silueta') for t in [B.etiquetas(a)]]
    E['hojas'] = [(a, *[float(v) for v in t['puerta'].split(':')]) for a in G.get_all_actors_of_class(w, unreal.StaticMeshActor) for t in [B.etiquetas(a)] if isinstance(t.get('puerta'), str)]
    # Luces: la intensidad de base se anota una sola vez, antes de tocarla.
    vistas = {a for a, *_ in E['luces']}
    for tipo in ('lampara_falla', 'llama'):
        for a in G.get_all_actors_with_tag(w, tipo):
            if a in vistas:
                continue
            c = a.get_component_by_class(unreal.LightComponent)
            if c:
                E['luces'].append((a, tipo, c.set_intensity, c.get_editor_property('intensity'), random.uniform(0, 50)))
                continue
            c = a.get_component_by_class(unreal.StaticMeshComponent)
            if c:
                m = c.create_dynamic_material_instance(0)
                E['luces'].append((a, tipo, lambda v, m=m: m.set_scalar_parameter_value('Intensidad', v), m.get_scalar_parameter_value('Intensidad'), random.uniform(0, 50)))
    # Un cielo ilumina a través de las paredes finas: en interiores, cada zona puede bajarlo con «cielo».
    for a in G.get_all_actors_of_class(w, unreal.SkyLight):
        c = a.get_component_by_class(unreal.SkyLightComponent)
        k = a.get_path_name()
        if k not in E['cielos'] or not vivo(E['cielos'][k][0]):
            E['cielos'][k] = [c, E['cielos'][k][1] if k in E['cielos'] else c.get_editor_property('intensity'), None]


def vivo(c):
    # Al alejarse, un mapa se descarga y sus componentes dejan de existir.
    try:
        return unreal.SystemLibrary.is_valid(c) and c.get_editor_property('intensity') >= 0
    except Exception:
        return False


def falla(dt):
    F['t'] -= dt
    if F['t'] <= 0:
        if F['n'] > 0:
            F['n'] -= 1
            F['meta'] = 1. if F['meta'] < .9 else random.uniform(.12, .45)
            F['t'] = random.uniform(.26, .42)
        elif F['meta'] < .9:
            F['meta'], F['t'] = 1., random.uniform(2.5, 9.)
        else:
            F['n'], F['meta'], F['t'] = random.choice((1, 1, 3)), random.uniform(.12, .45), random.uniform(.26, .42)
    F['v'] += (F['meta'] - F['v']) * (1 - math.exp(-22 * dt))
    return F['v']


def llama(t):
    return .86 + .07 * math.sin(t * 5.3) + .045 * math.sin(t * 8.9 + 1.3) + .035 * math.sin(t * 2.1 + .4)


def cuadro(dt):
    w = B.mundo()
    if not w:
        if E['w'] is not None:
            E.update(w=None, fog=None, act=None, sil=[], hojas=[], ang={}, luces=[], cielos={})
        return
    if E['w'] is not w:
        E.update(w=w, t=0., act=None, luces=[], cielos={}, ang={})
        leer(w)
    E['t'] -= dt
    E['reloj'] += dt
    if E['t'] <= 0:
        E['t'] = 1.
        E['luces'] = [q for q in E['luces'] if unreal.SystemLibrary.is_valid(q[0])]
        buscar(w)
    if E['luces']:
        v = falla(dt)
        for a, tipo, poner, base, fase in E['luces']:
            poner(base * (v if tipo == 'lampara_falla' else llama(E['reloj'] + fase)))
    c, pc = B.jugador(w)
    if not c:
        return
    q = unreal.GameplayStatics.get_player_camera_manager(w, 0).get_camera_location()
    x, y, z = q.x / 100, -q.y / 100, q.z / 100
    zona = next((q for cs, q in ZONAS if any(b[0] <= x <= b[1] and b[2] <= y <= b[3] and b[4] <= z <= b[5] for b in cs)), GENERAL)
    if E['act'] is None:
        E['act'] = dict(zona)
        if E['fog']:
            aplicar(E['fog'], zona)
    elif E['act'] != zona:
        k = 1 - math.exp(-1.6 * dt)

        def m(a, b):
            if isinstance(a, tuple):
                return tuple(m(i, j) for i, j in zip(a, b))
            return b if abs(b - a) < 1e-3 * max(1., abs(b)) else a + (b - a) * k
        E['act'] = {n: m(E['act'][n], zona[n]) for n in zona}
        if E['fog']:
            aplicar(E['fog'], E['act'])
    for q in E['cielos'].values():
        if q[2] != E['act']['cielo'] and vivo(q[0]):
            q[2] = E['act']['cielo']
            q[0].set_intensity(q[1] * q[2])
    p = c.get_actor_location()
    for a, cerca, lejos in E['sil']:
        s = a.get_actor_location()
        d, o = math.hypot(p.x - s.x, p.y - s.y) / 100, a.get_editor_property('hidden')
        if d < cerca and not o:
            a.set_actor_hidden_in_game(True)
        elif d > lejos and o:
            a.set_actor_hidden_in_game(False)
    for a, tope, radio in E['hojas']:
        n, s = a.get_name(), a.get_actor_location()
        o, base = E['ang'].get(n) or (0., a.get_actor_rotation().yaw)
        meta = tope if math.hypot(p.x - s.x, p.y - s.y) / 100 < radio and abs(p.z - s.z) < 260 else 0.
        E['ang'][n] = (o, base)
        if abs(meta - o) < .05:
            continue
        o += (meta - o) * (1 - math.exp(-3.2 * dt))
        o = meta if abs(meta - o) < .05 else o
        E['ang'][n] = (o, base)
        a.set_actor_rotation(unreal.Rotator(0, 0, base + o), True)
        # Mientras gira no choca: si no, empuja al jugador contra la pared.
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if abs(o) < 4 else unreal.CollisionEnabled.NO_COLLISION)


def al_fallar():
    E.update(t=0., sil=[], hojas=[], luces=[])


def iniciar():
    B.enganchar('ambiente', cuadro, al_fallar)

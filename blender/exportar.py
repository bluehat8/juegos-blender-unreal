"""Exporta una escena de Blender para armarla en Unreal: une por zona y material, quita lo perfecto y anota luces, aguas, sonidos y cámaras.
  blender -b Laguna.blend -P exportar.py -- Laguna            (desde la carpeta que tiene juego.json)
o, desde un generador propio:  import exportar; exportar.exportar('Laguna')

Qué significa cada cosa en Blender (medidas en metros, z arriba):
  Colección de primer nivel   una zona. Sus objetos se unen por material en SM_<Zona>_<Material>.
  Propiedad «modelo»          pieza con su propia UV (escaneos, muebles, plantas): se guarda una vez y se repite donde haga falta.
  Propiedad «puerta»          grados que gira al acercarse; el origen del objeto va en la bisagra. «radio»: a cuántos metros (2.2).
  Propiedad «etiquetas»       para el juego: lampara_falla, llama, silueta... «movil»: se mueve. «sin_choque», «sin_sombra».
  Luz (punto, foco, área)     «lumenes», «temperatura» (K), «ies» (pantalla, campana, candil), «radio», «niebla», «sin_sombra», «etiquetas».
  Cámara                      una vista para las capturas.
  Vacío INICIO                donde aparece el jugador; mira hacia su eje Y.
  Vacío LUGAR_x               sitio al que se tiene que poder llegar a pie.
  Vacío CUBO AGUA_x           agua para nadar: la tapa del cubo es la superficie. «agua»: clara, laguna, lago, mar, pozo. «tunel», «superficie», «aire».
  Vacío CUBO SONIDO_A_x       ambiente; «volumen», «caida», «calla» (m: se corta si el jugador se arrima).
  Vacío CUBO VOZ_x            algo que suena de vez en cuando desde ahí adentro: «suena», «cada», «alcance», «cerca», «sigue», «atras», «veces» (juego_noche.py).
  Vacío CUBO NIEBLA_x: den, alt, color, desde, vol, albedo, cielo.   EXPOSICION_x: ev, sesgo.
  Vacío CUBO AVISO            dónde se recomienda la linterna; «buceando».
  Vacío CUBO EVENTO_x         al entrar pasa algo: «apaga», «enciende», «suena», «muestra», «oculta», «espera», «tras», «al_salir» (juego_eventos.py).
  Curva CAMINO_x              por dónde anda algo: «velocidad», «arranca», «espera», «aparece», «al_final», «andar»: carreta (baches y peso). Lo que la recorre (piezas, luces y sonidos)
                              lleva la propiedad «recorre»: x, y se modela parado en el primer punto. «rueda»: radio. «paso»: [grados, fase, zancada].
                              «para» (m), «pausa» (s), «mira» (grados), «revela» (linterna): se detiene, gira la pieza «gesto»: capucha hacia el jugador y,
                              si la alumbran, cae y deja ver la pieza «gesto»: cabeza (ver references/estetica_terror.md).
  Propiedades «grupo» y «oculto»  para mostrar o esconder piezas desde un evento.
  Propiedad «clima» de la escena: noche_luna, atardecer, dia, terror, interior.
  Propiedad «clima_cambios»   JSON con lo que cambia de ese clima; un bloque (sol, niebla) se reemplaza entero. Ej.: {"cinta": {}} suma la cámara vieja.
Las recetas de los materiales salen de materiales.json (junto a juego.json), de formas.receta() o del propio material de Blender.
"""
import json
import math
import re
import sys
import unicodedata
from pathlib import Path
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector, noise

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / 'scripts'))
from comun import Juego

MARCAS = ('INICIO', 'LUGAR_', 'AGUA_', 'SONIDO_', 'VOZ_', 'NIEBLA_', 'EXPOSICION_', 'AVISO', 'EVENTO_', 'CAMINO_')
VISIBLES = ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META')
RNG = np.random.default_rng(606)


def slug(s):
    """«Paja vieja.001» → PajaVieja"""
    s = unicodedata.normalize('NFKD', re.sub(r'\.\d+$', '', s)).encode('ascii', 'ignore').decode()
    return ''.join(p[:1].upper() + p[1:] for p in re.split(r'[^A-Za-z0-9]+', s) if p) or 'SinNombre'


def llano(v):
    # Las propiedades de Blender y los números de numpy no entran en JSON.
    if hasattr(v, 'to_list'):
        return [llano(x) for x in v.to_list()]
    if hasattr(v, 'to_dict'):
        return v.to_dict()
    if isinstance(v, (list, tuple, Vector, Quaternion)):
        return [llano(x) for x in v]
    return round(float(v), 5) if isinstance(v, (float, np.floating)) else v


def props(ob):
    q = {k: llano(ob[k]) for k in ob.keys() if not k.startswith(('_', 'cycles'))}
    if isinstance(q.get('etiquetas'), str):
        q['etiquetas'] = [t.strip() for t in q['etiquetas'].split(',') if t.strip()]
    # Lo que se mueve o se esconde viaja como etiqueta del actor.
    de = [k + ':' + (':'.join('%g' % v for v in q[k]) if isinstance(q[k], list) else str(q[k])) for k in ('recorre', 'rueda', 'paso', 'gesto', 'grupo', 'floja', 'cuelga') if k in q] + (['oculto'] if q.get('oculto') else [])
    if de:
        q['etiquetas'] = list(q.get('etiquetas', [])) + de
        q['movil'] = q.get('movil') or 'recorre' in q
    return q


def srgb(c):
    return [round(float(12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055), 4) for v in np.clip(list(c)[:3], 0, 1)]


def de_blender(m):
    """Receta sacada del material de Blender, para lo que todavía no tiene una propia."""
    p = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.node_tree else None
    if not p:
        return dict(tipo='superficie', color=srgb(m.diffuse_color) if m else [.7, .7, .7], rugosidad=.8)
    e = p.inputs['Emission Strength'].default_value
    if e > 0 and max(p.inputs['Emission Color'].default_value[:3]) > 0:
        return dict(tipo='emisivo', color=srgb(p.inputs['Emission Color'].default_value), nits=round(float(e) * 20, 1))
    return dict(tipo='superficie', color=srgb(p.inputs['Base Color'].default_value), rugosidad=round(float(p.inputs['Roughness'].default_value), 3), metalico=round(float(p.inputs['Metallic'].default_value), 3))


def coords(me, mw=None):
    c = np.empty(len(me.vertices) * 3, 'f')
    me.vertices.foreach_get('co', c)
    c = c.reshape(-1, 3)
    if mw is None:
        return c
    m = np.array(mw)
    return c @ m[:3, :3].T + m[:3, 3]


def caja_de(ob):
    p = np.array([list(ob.matrix_world @ (Vector((x, y, z)) * ob.empty_display_size)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
    a, b = p.min(0), p.max(0)
    return [round(float(v), 4) for v in (a[0], b[0], a[1], b[1], a[2], b[2])]


def zona(ob):
    for c in bpy.context.scene.collection.children:
        if ob.name in c.all_objects:
            return slug(c.name)
    return 'General'


def al_derecho(me):
    """Da vuelta las piezas cerradas que tienen las caras hacia adentro. No se nota a la vista (los materiales se dibujan de los dos lados),
    pero Unreal lee su tapa como un techo: el personaje no puede subirse a esa vereda ni a ese escalón. Devuelve (corregidas, dudosas)."""
    n = len(me.polygons)
    if not n:
        return 0, 0
    leer = lambda c, k, d, forma=None: (lambda a: (c.foreach_get(k, a), a)[1])(np.empty(d, 'f' if k == 'co' else 'i'))
    P = leer(me.vertices, 'co', len(me.vertices) * 3).reshape(-1, 3).astype(float)
    E = leer(me.edges, 'vertices', len(me.edges) * 2).reshape(-1, 2)
    lv, le = leer(me.loops, 'vertex_index', len(me.loops)), leer(me.loops, 'edge_index', len(me.loops))
    lt = leer(me.polygons, 'loop_total', n)
    g = np.arange(len(P))
    while True:                                                   # cada isla de vértices unidos recibe un número
        m = np.minimum(g[E[:, 0]], g[E[:, 1]])
        h = g.copy()
        np.minimum.at(h, E[:, 0], m)
        np.minimum.at(h, E[:, 1], m)
        h = h[h]
        if (h == g).all():
            break
        g = h
    N = len(P)
    cerrada = np.bincount(g[E[:, 0]], np.bincount(le, minlength=len(E)) != 2, N) == 0
    me.calc_loop_triangles()
    T = leer(me.loop_triangles, 'vertices', len(me.loop_triangles) * 3).reshape(-1, 3)
    c = P.mean(0)
    a, b, d = (P[T[:, k]] - c for k in range(3))
    vol = np.bincount(g[T[:, 0]], np.einsum('ij,ij->i', a, np.cross(b, d)) / 6, N)
    area = np.bincount(g[T[:, 0]], np.linalg.norm(np.cross(b - a, d - a), axis=1) / 2, N)
    mal = cerrada & (vol < -1e-9)
    cuarto = mal & (-2 * vol / np.maximum(area, 1e-9) > .8)       # algo tan ancho puede ser una sala hecha para verse por dentro: no se toca
    mal &= ~cuarto
    if mal.any():
        q = mal[g[lv[np.cumsum(lt) - lt]]]
        if q.all():
            me.flip_normals()
        else:
            for k in np.flatnonzero(q):
                me.polygons[int(k)].flip()
        me.update()
    return int(mal.sum()), int(cuarto.sum())


def trozos(ob, me):
    """Separa una malla por material (en coordenadas de mundo) sin pasar por operadores: es 15 veces más rápido."""
    nl, npol = len(me.loops), len(me.polygons)
    if not npol:
        return
    P = coords(me, ob.matrix_world)
    lv, lt, mi = np.empty(nl, np.int32), np.empty(npol, np.int32), np.empty(npol, np.int32)
    me.loops.foreach_get('vertex_index', lv)
    me.polygons.foreach_get('loop_total', lt)
    me.polygons.foreach_get('material_index', mi)
    if ob.matrix_world.determinant() < 0:       # reflejado: hay que dar vuelta las caras
        ini = np.r_[0, np.cumsum(lt)[:-1]]
        lv = lv[np.concatenate([np.arange(i + t - 1, i - 1, -1) for i, t in zip(ini, lt)])]
    a = me.color_attributes.get('Variacion')
    C = None
    if a and a.domain == 'CORNER':
        C = np.empty(nl * 4, 'f')
        a.data.foreach_get('color', C)
        C = C.reshape(-1, 4)
    for k in np.unique(mi):
        q = mi == k
        e = np.repeat(q, lt)
        u, inv = np.unique(lv[e], return_inverse=True)
        m = me.materials[k] if k < len(me.materials) else None
        yield m, P[u], inv.astype(np.int32), lt[q], C[e] if C is not None else None


def juntar(nombre, partes, mat):
    """Una sola malla con todas las partes, y en el color de vértice el tono propio de cada una."""
    V, LV, LT, C, nv = [], [], [], [], 0
    for P, lv, lt, c, tono in partes:
        V.append(P)
        LV.append(lv + nv)
        LT.append(lt)
        C.append(c if c is not None else np.tile(np.array([*tono, .5, 1.], 'f'), (len(lv), 1)))
        nv += len(P)
    V, LV, LT, C = map(np.concatenate, (V, LV, LT, C))
    me = bpy.data.meshes.new(nombre)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.astype('f').ravel())
    me.loops.add(len(LV))
    me.loops.foreach_set('vertex_index', LV)
    me.polygons.add(len(LT))
    me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(LT)[:-1]].astype(np.int32))
    me.polygons.foreach_set('loop_total', LT)
    me.update(calc_edges=True)
    a = me.color_attributes.new('Variacion', 'BYTE_COLOR', 'CORNER')
    a.data.foreach_set('color', C.astype('f').ravel())
    me.validate()
    me.materials.append(mat)
    o = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def ablandar(me, amp, f):
    """Deforma con un campo continuo en el espacio: nada queda perfecto y las piezas que se tocan siguen juntas."""
    P, D = coords(me), []
    for p in P:
        q = Vector(p) * f
        D.append(noise.noise_vector(q) + .4 * noise.noise_vector(q * 2.7 + Vector((3.1, 7.7, 1.3))))
    me.vertices.foreach_set('co', (P + np.array(D, 'f').reshape(-1, 3) * amp).ravel())
    me.update()


def uv_en_metros(me):
    """Proyección por la cara que manda: 1 unidad de UV = 1 metro, así todas las texturas tienen su tamaño real."""
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name='UVMetros')
    nl, npol = len(me.loops), len(me.polygons)
    vi, tot, fn = np.empty(nl, np.int32), np.empty(npol, np.int32), np.empty(npol * 3, 'f')
    me.loops.foreach_get('vertex_index', vi)
    me.polygons.foreach_get('loop_total', tot)
    me.polygons.foreach_get('normal', fn)
    n, p = np.repeat(fn.reshape(-1, 3), tot, axis=0), coords(me)[vi]
    ax = np.abs(n).argmax(1)
    s = np.where(np.take_along_axis(n, ax[:, None], 1)[:, 0] >= 0, 1., -1.)
    u = np.where(ax == 0, -p[:, 1] * s, np.where(ax == 1, p[:, 0] * s, p[:, 0]))
    v = np.where(ax == 2, p[:, 1] * s, p[:, 2])
    me.uv_layers[0].data.foreach_set('uv', np.c_[u, v].astype('f').ravel())


def terminar(me, r, metros=True):
    """Suelda, bisela los cantos («duro», en metros) y decide dónde el sombreado es liso y dónde hay arista."""
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    if r.get('duro'):
        es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(40)]
        try:
            bmesh.ops.bevel(bm, geom=es + list({v for e in es for v in e.verts}), offset=r['duro'], offset_type='OFFSET', segments=2, profile=.5, affect='EDGES', clamp_overlap=True)
        except Exception as e:
            print('bisel', me.name, e)
    lim = math.radians(r.get('suave', 35))
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) != 2 or e.calc_face_angle(math.pi) > lim)
    bm.to_mesh(me)
    bm.free()
    if r.get('blando'):
        ablandar(me, *r['blando'])
    if metros:
        uv_en_metros(me)


def curvas(accion):
    """Las curvas de una acción, con la forma nueva (capas) o la vieja."""
    if hasattr(accion, 'layers') and len(accion.layers):
        return [f for c in accion.layers for s in c.strips for b in s.channelbags for f in b.fcurves]
    return list(getattr(accion, 'fcurves', ()))


def agrandar(ob, m, k):
    """Malla, huesos y movimiento k veces más grandes."""
    ob.data.transform(Matrix.Scale(k, 4))
    m.data.transform(Matrix.Scale(k, 4))
    m.location = m.location * k
    for f in curvas(ob.animation_data.action):
        if f.data_path.endswith('location'):
            v = np.empty(len(f.keyframe_points) * 2, 'f')
            for c in ('co', 'handle_left', 'handle_right'):
                f.keyframe_points.foreach_get(c, v)
                v[1::2] *= k
                f.keyframe_points.foreach_set(c, v)
            f.update()


def esqueleto(ob, q, escena, out, limpio):
    """Un esqueleto con su malla y su animación, en un FBX propio y parado en el origen. En Unreal lo mueve el juego."""
    sc, vl, n, donde = bpy.context.scene, bpy.context.view_layer, 'SK_' + slug(ob.name), ob.matrix_world.copy()
    m = next(o for o in ob.children if o.type == 'MESH')
    ks = limpio(m.data)
    if not m.data.color_attributes:
        a = m.data.color_attributes.new('Variacion', 'BYTE_COLOR', 'CORNER')
        a.data.foreach_set('color', np.tile(np.array([.5, .5, .5, 1.], 'f'), len(m.data.loops)))
    antes = ob.name, m.name
    ob.matrix_world, ob.name, m.name = Matrix.Identity(4), 'Armature', n           # con ese nombre, Unreal no agrega un hueso de más
    a, f, z, _ = q['animado']
    sc.render.fps, sc.frame_start, sc.frame_end = 30, 0, int(a + f + z)
    for o in vl.objects:
        o.select_set(o in (ob, m))
    vl.objects.active = ob
    # En centímetros de verdad. En metros, Unreal agranda la malla pero no la animación: al moverse, el animal mide 2 cm y parece que no está.
    unidad = sc.unit_settings.scale_length
    agrandar(ob, m, 100.)
    sc.unit_settings.scale_length = .01
    bpy.ops.export_scene.fbx(filepath=str(out / ('%s_%s.fbx' % (escena, n))), use_selection=True, object_types={'ARMATURE', 'MESH'}, add_leaf_bones=False, use_armature_deform_only=False, mesh_smooth_type='FACE', colors_type='LINEAR',
                             bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0., path_mode='STRIP')
    sc.unit_settings.scale_length = unidad
    agrandar(ob, m, .01)
    ob.matrix_world, (ob.name, m.name) = donde, antes
    vl.update()
    loc, rot, _ = donde.decompose()
    return dict(nombre=n, pos=llano(loc), giro=llano(rot), materiales=ks, etiquetas=list(q.get('etiquetas', [])) + ['anim:' + ':'.join('%g' % v for v in q['animado'])])


def exportar(nombre, juego=None):
    j = Juego(juego)
    sc = bpy.context.scene
    en = j.recorrido.get('lugar', {}).get(nombre)                 # [x, y, giro]: dónde va esta escena en el mundo unido
    if en and not sc.get('en_su_lugar'):
        bpy.context.view_layer.update()
        M = Matrix.Translation((en[0], en[1], 0)) @ Matrix.Rotation(math.radians(en[2]), 4, 'Z')
        for o, m in [(o, M @ o.matrix_world) for o in sc.objects if not o.parent]:
            o.matrix_world = m
        sc['en_su_lugar'] = True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    propias = json.loads(sc.get('recetas', '{}'))
    f = j.ruta.parent / 'materiales.json'
    propias.update(json.loads(f.read_text('utf-8')) if f.exists() else {})
    MAT, mats, grupos, piezas, modelos, hechas = {}, {}, {}, [], {}, []
    vueltas, dudosas = {}, {}
    D = dict(escena=nombre, clima=sc.get('clima', 'noche_luna'), luces=[], aguas=[], sonidos=[], nieblas=[], exposiciones=[], voces=[], esqueletos=[], eventos={}, caminos={}, lugares={}, camaras={}, inicio=None, aviso=None)
    if sc.get('clima_cambios'):
        D['clima_cambios'] = json.loads(sc['clima_cambios'])

    def clave(m):
        k = slug(m.name) if m else 'SinMaterial'
        if k not in MAT:
            MAT[k] = propias.get(k) or de_blender(m)
            mats[k] = bpy.data.materials.get(k) or bpy.data.materials.new(k)
            if k not in propias:
                print('  sin receta, uso la de Blender:', k)
        return k

    def limpio(me):
        """Los materiales de la malla, con los nombres que espera Unreal."""
        ks = [clave(m) for m in me.materials] or [clave(None)]
        for i, x in enumerate(ks):
            if i < len(me.materials):
                me.materials[i] = mats[x]
            else:
                me.materials.append(mats[x])
        return ks

    out = j.dir_importar / 'Escenas'
    out.mkdir(parents=True, exist_ok=True)
    obs = [o for o in sc.objects if not o.hide_render and o.visible_get() and not o.get('de_esqueleto')]
    for ob in obs:
        q, n = props(ob), ob.name
        if ob.type == 'EMPTY':
            c, k = caja_de(ob), re.sub(r'\.\d+$', '', n)
            pos = llano(ob.matrix_world.translation)
            if k == 'INICIO':
                d = ob.matrix_world.to_3x3() @ Vector((0, 1, 0))
                D['inicio'] = dict(pos=pos, rumbo=round(math.degrees(math.atan2(d.y, d.x)), 2))
            elif k.startswith('LUGAR_'):
                D['lugares'][n[6:]] = pos
            elif k.startswith('AGUA_'):
                D['aguas'].append(dict(nombre=n[5:], caja=c, **q))
            elif k.startswith('SONIDO_'):
                D['sonidos'].append(dict(nombre=k[7:], caja=c, **q))
            elif k.startswith('VOZ_'):
                D['voces'].append(dict(nombre=k[4:], caja=c, **q))
            elif k.startswith('NIEBLA_'):
                D['nieblas'].append(dict(nombre=n[7:], cajas=[c], **q))
            elif k.startswith('EXPOSICION_'):
                D['exposiciones'].append(dict(nombre=n[11:], caja=c, **q))
            elif k.startswith('EVENTO_'):
                D['eventos'][k[7:]] = dict(caja=c, **q)
            elif k == 'AVISO':
                D['aviso'] = dict(caja=c, **q)
        elif ob.type == 'ARMATURE' and 'animado' in q:
            D['esqueletos'].append(esqueleto(ob, q, nombre, out, limpio))
        elif ob.type == 'CAMERA':
            d = ob.matrix_world.to_3x3() @ Vector((0, 0, -1))
            D['camaras'][n] = dict(pos=llano(ob.matrix_world.translation), mira=llano(ob.matrix_world.translation + d * 5), fov=round(math.degrees(ob.data.angle_x), 1))
        elif ob.type == 'LIGHT':
            l, m = ob.data, ob.matrix_world.to_3x3()
            q = {**props(l), **q}
            if l.type == 'SUN':
                print('  el sol y la luna los pone el clima de la escena; no exporto', n)
                continue
            if 'lumenes' not in q:
                print('  ATENCIÓN: la luz', n, 'no tiene «lumenes»; estimo a partir de los vatios')
            e = dict(nombre=n, tipo=dict(POINT='point', SPOT='spot', AREA='rect')[l.type], pos=llano(ob.matrix_world.translation), dir=llano((m @ Vector((0, 0, -1))).normalized()), der=llano((m @ Vector((1, 0, 0))).normalized()),
                     lumenes=q.get('lumenes', round(l.energy * 10, 1)), temp=q.get('temperatura', 2700.), color=[round(float(v), 3) for v in l.color], radio=q.get('radio', 9.), niebla=q.get('niebla', 1.), sombra=q.get('sombra', not q.get('sin_sombra', False)))
            if l.type == 'AREA':
                e['tam'] = [round(float(l.size), 3), round(float(l.size_y if l.shape in ('RECTANGLE', 'ELLIPSE') else l.size), 3)]
            elif l.type == 'SPOT':
                e['cono'] = [round(math.degrees(l.spot_size) / 2 * (1 - l.spot_blend), 1), round(math.degrees(l.spot_size) / 2, 1)]
            e.update({k: q[k] for k in ('ies', 'etiquetas', 'bulbo') if k in q})
            D['luces'].append(e)
        elif ob.type == 'CURVE' and n.startswith('CAMINO_'):
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
            D['caminos'][n[7:]] = dict(puntos=[llano(ob.matrix_world @ v.co) for v in me.vertices], **q)
            bpy.data.meshes.remove(me)
        elif ob.type in VISIBLES:
            suelta = any(k in q for k in ('modelo', 'puerta', 'movil', 'etiquetas'))
            if suelta:
                k = ('MD_' + slug(str(q['modelo']) if isinstance(q.get('modelo'), str) else ob.data.name)) if not q.get('puerta') else 'PT_' + slug(n)
                if k not in modelos:
                    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
                    ks = limpio(me)
                    propia = bool(q.get('modelo')) and len(me.uv_layers) > 0
                    if not propia:
                        terminar(me, MAT[ks[0]])
                    if not me.color_attributes:
                        a = me.color_attributes.new('Variacion', 'BYTE_COLOR', 'CORNER')
                        a.data.foreach_set('color', np.tile(np.array([.5, .5, .5, 1.], 'f'), len(me.loops)))
                    me.name = k
                    o = bpy.data.objects.new(k, me)
                    sc.collection.objects.link(o)
                    modelos[k] = dict(materiales=ks, sin_choque=bool(q.get('sin_choque')), sin_sombra=bool(q.get('sin_sombra')))
                    hechas.append(o)
                loc, rot, esc = ob.matrix_world.decompose()
                et = list(q.get('etiquetas', []))
                if q.get('puerta'):
                    et.append('puerta:%.1f:%.1f' % (-float(q['puerta']), q.get('radio', 2.2)))        # el giro cambia de signo al pasar a Unreal
                piezas.append(dict(malla=k, nombre=n, pos=llano(loc), giro=llano(rot), escala=llano(esc), movil=bool(q.get('puerta') or q.get('movil')), etiquetas=et, carpeta='Piezas/' + zona(ob)))
                continue
            me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
            x = al_derecho(me)
            for quien, v in zip((vueltas, dudosas), x):
                if v:
                    k = re.sub(r'[ _.]*\d+$', '', n)
                    quien[k] = quien.get(k, 0) + v
            z, sin = zona(ob), q.get('sin_choque', False)
            for m, P, lv, lt, c in trozos(ob, me):
                # Las caras de una misma pieza comparten tono: una tabla, una teja o un ladrillo se distinguen de sus vecinos.
                grupos.setdefault((z, clave(m), bool(sin)), []).append((P, lv, lt, c, RNG.random(2)))
            bpy.data.meshes.remove(me)
    if vueltas:
        print('  tenían las caras al revés y las di vuelta:', ', '.join('%s (%d)' % q for q in sorted(vueltas.items(), key=lambda q: -q[1])))
    if dudosas:
        print('  ATENCIÓN: cerradas, grandes y con las caras hacia adentro. Si no son salas para ver por dentro, dalas vuelta:', ', '.join(sorted(dudosas)))
    if not D['inicio']:
        sys.exit('Falta el vacío INICIO: el juego no sabe dónde empezar.')
    M, lo, hi = {}, np.full(3, 1e9), np.full(3, -1e9)
    for (z, k, sin), partes in sorted(grupos.items()):
        n = 'SM_%s_%s%s' % (z, k, '_Libre' if sin else '')
        o = juntar(n, partes, mats[k])
        terminar(o.data, MAT[k])
        p = coords(o.data)
        lo, hi = np.minimum(lo, p.min(0)), np.maximum(hi, p.max(0))
        r = MAT[k]
        M[n] = dict(materiales=[k], sin_choque=bool(sin or r.get('choque') is False or r.get('tipo') == 'hoja'), sin_sombra=r.get('sombra') is False)
        hechas.append(o)
    M.update(modelos)
    if len(hechas) == 1:
        # A un FBX con una sola malla Unreal le pone el nombre del archivo.
        x = hechas[0].copy()
        x.data, x.name = x.data.copy(), 'SM_Relleno'
        sc.collection.objects.link(x)
        hechas.append(x)
    D.update(mallas=M, piezas=piezas, materiales=MAT, caja=[round(float(v), 2) for v in (lo[0] - .5, hi[0] + .5, lo[1] - .5, hi[1] + .5, lo[2] - .5, hi[2] + 6.)])
    bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects:
        if o:
            o.select_set(False)
    for o in hechas:
        o.select_set(True)
    bpy.context.view_layer.objects.active = hechas[0]
    bpy.ops.export_scene.fbx(filepath=str(out / (nombre + '.fbx')), use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
                             mesh_smooth_type='FACE', use_mesh_modifiers=False, colors_type='LINEAR', add_leaf_bones=False, path_mode='STRIP', use_triangles=False)
    (out / (nombre + '.json')).write_text(json.dumps(D, ensure_ascii=False, indent=1), 'utf-8')
    tri = sum(len(p.vertices) - 2 for o in hechas for p in o.data.polygons)
    # Las mallas unidas eran solo para exportar: si quedan, la escena se ve doble.
    for me in [o.data for o in hechas]:
        bpy.data.meshes.remove(me)
    print('EXPORTADO %s: %d mallas, %d piezas, %d triángulos, %d luces, %d aguas, %d sonidos, %d cámaras, %d lugares' % (
        nombre, len(M), len(piezas), tri, len(D['luces']), len(D['aguas']), len(D['sonidos']), len(D['camaras']), len(D['lugares'])))
    print('materiales:', ', '.join(sorted(MAT)))
    return D


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if not a:
        sys.exit(__doc__)
    exportar(a[0])

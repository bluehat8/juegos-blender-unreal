"""Pasos: suenan en el momento en que la cámara baja (los pide juego_camara) y cambian según lo que se pisa.
El piso se reconoce por el nombre del material que hay debajo: «Tablazon» o «Viga» son madera; «Vereda» o «Cantera», piedra; lo demás, tierra.
Para forzarlo, la receta del material lleva pisa='Madera'. Un piso nuevo son sus sonidos A_Paso_<Piso>_1 a 4 y sus palabras acá.
"""
import random
import unreal
import juego_base as B

PALABRAS = dict(Madera=('tabl', 'mader', 'viga', 'duela', 'roble', 'parquet', 'horcon', 'muelle', 'palo'),
                Piedra=('vereda', 'piedra', 'cantera', 'baldos', 'losa', 'cement', 'concret', 'marmol', 'travertin', 'ladrill', 'teja', 'mosaico', 'azulejo'))
VARIANTES, VOLUMEN = 4, float(B.DATOS.get('pasos', 1.))
E = dict(ultimo=None, reg=[])


def piso(w, c):
    """Qué hay bajo los pies: 'Tierra', 'Piedra', 'Madera'… o None si no hay nada cerca."""
    p, h = c.get_actor_location(), c.capsule_component.get_scaled_capsule_half_height()
    r = unreal.SystemLibrary.line_trace_single(w, p, p - unreal.Vector(0, 0, h + 35.), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [c], unreal.DrawDebugTrace.NONE, True)
    t = r.to_tuple() if r else None
    if not t or not t[0]:
        return None
    m = t[10].get_material(0) if t[10] else None
    n = m.get_name() if m else ''
    n = n.split('_', 1)[1] if n.startswith(('MI_', 'M_')) else n
    fijo = B.del_mapa(w).get('pisos', {}).get(n)
    return fijo or next((k for k, q in PALABRAS.items() if any(x in n.lower() for x in q)), 'Tierra')


def pisar(w, c, volumen=.6, tono=1.):
    q = piso(w, c)
    if not q or VOLUMEN <= 0.:
        return
    k = random.choice([i for i in range(1, VARIANTES + 1) if (q, i) != E['ultimo']])           # nunca el mismo dos veces seguidas
    E['ultimo'] = (q, k)
    v = min(1.2, volumen * VOLUMEN * random.uniform(.88, 1.08))
    B.sonar(w, 'A_Paso_%s_%d' % (q, k), v, tono * random.uniform(.96, 1.04))
    E['reg'] = E['reg'][-199:] + [(unreal.GameplayStatics.get_time_seconds(w), q, k, round(v, 2))]

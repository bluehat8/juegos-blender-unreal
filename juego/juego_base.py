"""Lo que comparten los módulos del juego: datos, mundo en curso, teclas y el enganche a cada cuadro."""
import builtins
import json
import os
import traceback
import unreal

DATOS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'juego_datos.json'), encoding='utf-8'))
CONTENIDO = DATOS['contenido']
PRUEBA = {}          # las pruebas ponen acá las teclas simuladas: avance, lado, sube, fuerte, cabeceo, giro, F
FIJO = None          # al grabar un video cada cuadro tarda más que en el juego: acá va su duración (1/30) para que todo siga a tiempo
NEVER = unreal.PropertyAccessChangeNotifyMode.NEVER


def pon(o, k, v):
    # Sin avisar al editor: el aviso vuelve a registrar el componente y cuesta 8 a 12 ms por cuadro.
    o.set_editor_property(k, v, NEVER)


_mundo = [None, 0]


def mundo():
    """El mundo en juego, o None. En el editor se pide cada vez: guardarlo impide cerrar bien la partida."""
    try:
        s = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        if s:
            return s.get_game_world()
    except Exception:
        pass
    if _mundo[0] is None:
        _mundo[1] -= 1
        if _mundo[1] < 0:
            _mundo[1] = 30
            _mundo[0] = next((o for o in unreal.ObjectIterator(unreal.World) if unreal.GameplayStatics.get_player_controller(o, 0)), None)
    return _mundo[0]


def del_mapa(w):
    """Niebla, zonas y aviso del mapa en curso (los escribe el importador)."""
    return DATOS.get('mapas', {}).get(unreal.GameplayStatics.get_current_level_name(w, True), {})


def jugador(w):
    G = unreal.GameplayStatics
    return G.get_player_character(w, 0), G.get_player_controller(w, 0)


_teclas = {}


def _tecla(n):
    if n not in _teclas:
        _teclas[n] = unreal.Key()
        _teclas[n].import_text(n)
    return _teclas[n]


def tecla(pc, *nombres):
    return 1. if any(pc.is_input_key_down(_tecla(n)) for n in nombres) else 0.


def eje(pc, n):
    v = pc.get_input_analog_key_state(_tecla(n))
    return v if abs(v) > .15 else 0.


_recursos = {}


def recurso(ruta):
    """Carga un recurso del juego una sola vez; None si no está (así las piezas opcionales no llenan el registro de avisos)."""
    if ruta not in _recursos:
        r = CONTENIDO + '/' + ruta
        _recursos[ruta] = unreal.load_asset(r) if unreal.Paths.file_exists(unreal.Paths.project_content_dir() + r[len('/Game/'):] + '.uasset') else None
    return _recursos[ruta]


def sonar(w, nombre, vol=1., tono=1.):
    s = recurso('Sonidos/' + nombre)
    if s:
        unreal.GameplayStatics.play_sound2d(w, s, vol, tono)


def sonar_en(w, nombre, p, vol=1., tono=1., alcance='Suelto'):
    """Un sonido suelto en un lugar: se apaga y se apaga de agudos con la distancia. alcance: Suelto (45 m) o Lejos (160 m)."""
    s = recurso('Sonidos/' + nombre)
    if s:
        unreal.GameplayStatics.play_sound_at_location(w, s, p, unreal.Rotator(), vol, tono, 0., recurso('Sonidos/SA_' + alcance))


def rayo(w, ignora, a, b):
    """Primer choque entre a y b: (punto, normal) o None."""
    h = unreal.SystemLibrary.line_trace_single(w, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [ignora], unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h else None
    return (t[5], t[7]) if t and t[0] else None


def luz_de_mano():
    """El módulo de lo que se lleva en la mano: la linterna o el candil."""
    import importlib
    return importlib.import_module('juego_' + str(DATOS.get('luz') or 'linterna'))


def etiquetas(a):
    """Etiquetas «clave:valor» de un actor, como diccionario; las que no llevan valor quedan en True."""
    return {k: (v or True) for k, _, v in (str(t).partition(':') for t in a.get_editor_property('tags'))}


ERRORES = {}


def enganchar(nombre, cuadro, al_fallar=None):
    """Corre cuadro(dt) en cada cuadro. Los errores no cortan el juego: se cuentan y se escriben los tres primeros."""
    def seguro(dt):
        try:
            cuadro(FIJO or dt)
        except Exception as e:
            _mundo[0] = None
            ERRORES[nombre] = ERRORES.get(nombre, 0) + 1
            if al_fallar:
                al_fallar()
            # «is null»: se descargó un mapa y sus actores dejaron de existir. Es esperable; al_fallar los vuelve a buscar.
            if ERRORES[nombre] < 4 and 'is null' not in str(e):
                unreal.log_warning('[%s] %s' % (nombre, traceback.format_exc()))
    clave = '_juego_' + nombre
    if getattr(builtins, clave, None):
        unreal.unregister_slate_post_tick_callback(getattr(builtins, clave))
    setattr(builtins, clave, unreal.register_slate_post_tick_callback(seguro))

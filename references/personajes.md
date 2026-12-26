# Personajes

## Personaje propio
1. **Imagen** de cuerpo entero, de frente, brazos a 45°, palmas al frente, dedos separados, fondo liso, sin objetos ni capa. Con una pose agachada o recortada no sale un personaje animable.
2. **Malla** con Tripo (gasta créditos: decir cuánto y esperar el sí). En el plan gratis hay que elegir la versión 2.5, porque la más nueva no se puede descargar, y **no permite uso comercial**.
3. Revisar antes de seguir: dedos separados, brazos despegados del cuerpo, cara. Fallas típicas: gris del fondo pintado en manos y pies, cara pintada corrida respecto del relieve. Se corrige repintando la textura desde la imagen, no generando de nuevo.
4. **Esqueleto** del maniquí de Unreal: `personaje/exportar_maniqui.py`, `articulaciones.json` (revisarlo con `articulaciones.py`), `esqueleto.py`. Con los mismos ejes sirven todas las animaciones de Unreal.
5. **Animación de nado**: `nado.py -- vista.png` para mirarla, `nado.py` para exportarla. Funciona también con el maniquí, sin personaje propio.
6. `sesion.py …/personaje/importar_personaje.py`.

La cabeza va en un material aparte: en primera persona se oculta, si no el jugador ve su propio cuello.

Retocar la cara: mover de a poco y midiendo contra el dibujo. Empujar la mandíbula 5 cm la destrozó; ensanchar de costado con transición suave funcionó.

## Figuras quietas (apariciones, multitudes)
- Una sola malla buena y tres poses, giradas y escaladas, hacen una multitud creíble. Repetir 38 veces la misma, no.
- Lo que se ve lejos o a contraluz no necesita textura: necesita **silueta**.
- Etiqueta `silueta`: desaparece cuando el jugador se acerca.

## Personas y personajes reales
Un personaje de una serie sirve para uso personal; no se publica ni se vende. Tampoco se ponen caras de gente real.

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

## Animales
Un cuerpo rígido con patas que se balancean se ve de cartón por buena que sea la textura. `blender/cuadrupedo.py` le pone esqueleto a un buey y lo hace andar:
- Una vaca pisa **de a una**: atrás izquierda, adelante izquierda, atrás derecha, adelante derecha. En diagonal, de a dos, parece de juguete.
- La animación va **por distancia, no por tiempo**: así la pezuña apoyada no patina, ni cuando frena. Medido: menos de 2 mm por cuadro.
- Lo que da peso es lo que no son las patas: la cabeza que baja en cada tirón, la cadera que cae, la cola que llega tarde, y que uno de los dos renguee.
- **Con un modelo generado o escaneado** (una estatua sin huesos): `P.BUEY = 'buey.fbx'` y al lado `buey.json` con sus articulaciones, medidas sobre una vista de costado con cuadrícula. Cada pata lleva las suyas, porque estos modelos vienen a medio paso. Los pesos los reparte Blender; la cabeza, las orejas, la quijada y la cola se retocan con cajas (`retoque`). Se ve muchísimo mejor que uno hecho por código.
- Un modelo que trae solo color parece plástico: `preparar_escaneo.py -- carpeta Nombre relieve` saca el relieve fino y la rugosidad del color.

## Figuras quietas (apariciones, multitudes)
- Una sola malla buena y tres poses, giradas y escaladas, hacen una multitud creíble. Repetir 38 veces la misma, no.
- Lo que se ve lejos o a contraluz no necesita textura: necesita **silueta**.
- Etiqueta `silueta`: desaparece cuando el jugador se acerca.

## Personas y personajes reales
Un personaje de una serie sirve para uso personal; no se publica ni se vende. Tampoco se ponen caras de gente real.

# Estética de cinta de terror

La imagen que sirve de meta: [horror.jpg](https://github.com/mromidev/opus-5.6-workflow/blob/main/img/horror.jpg). Una sala en ruinas, una puerta iluminada desde atrás, una figura alta y quieta. Escena completa y lista para copiar: `ejemplos/casona_terror.py`.

## Por qué da miedo
1. **Una sola luz importante, y está del lado de lo que da miedo.** Viene de atrás de la puerta, fría, y convierte a la figura en un recorte. Nunca se le ilumina la cara.
2. **Casi todo está en penumbra, pero se adivina.** Los negros están levantados: hay columnas, sillas y escombros que el ojo tarda en encontrar. Negro total no asusta, aburre.
3. **El camino lleva hacia ella.** Tablones y charco apuntan a la puerta, y el charco repite la luz.
4. **Hay algo entre vos y ella.** Las columnas de adelante, cortadas por el cuadro, hacen sentir que uno está escondido mirando.
5. **Alguien lo está filmando.** Lente curva, foco blando, grano, color lavado: parece una prueba, no un juego.
6. **Está quieta.** No hace nada. El jugador hace el resto.

## Los números de esa imagen
Medidos con `comparar.py` (0 = negro, 1 = blanco). Son la meta para la captura:

| | 1 % | 10 % | 25 % | mitad | 75 % | 90 % | 99 % |
|---|---|---|---|---|---|---|---|
| luz | 0,11 | 0,15 | 0,18 | 0,24 | 0,33 | 0,41 | 0,61 |

Casi sin color (saturación 0,03) y apenas verdoso: rojo 0,92 y azul 0,94 por cada 1 de verde. Solo el 3 % es claro: la puerta y su reflejo. No hay ni un punto negro de verdad.

## Cómo se arma
- **La luna, casi nada** (0,1 lux). Con cinco veces más, la calle queda blanca y el candil no calienta: el miedo es que solo se vea lo que uno alumbra. Lo que viene se ve primero como silueta contra una pared apenas clara, y sus colores aparecen recién a tres metros. Los pelajes y telas también van más oscuros que de día.
- **Clima** `terror`: noche casi cerrada, exposición fija, niebla con volumen y la cámara vieja puesta.
- **Encuadre**: medir en la referencia dónde caen la puerta y las columnas y despejar la posición: `x = (px / mitad − 1) · distancia · tan(fov/2)`. Con eso el primer intento ya calza; a ojo llevó tres vueltas. Cámara a 1,6 m, ángulo de 60°.
- **Luces**, en `casona_terror.py`:
  - *atrás*: un foco dentro del cuarto, alto, que cruza la puerta hacia el jugador.
  - *relleno del cuarto*: suave, con `niebla` muy alta. Es lo que vuelve luminoso al aire de la puerta y recorta la figura.
  - *cámara*: débil y ancha detrás del jugador, sin niebla. Apenas dibuja las columnas de adelante, como el foquito de una filmadora.
  - *noche*: un toque azul por el techo roto.
- **Paredes**: `descascarado` 0,35, `mugre` 1, `grietas` 1,2, `macro` 0,45, contraste del escaneo 1,5. El color de base, oscuro: 0,40. Las columnas, algo más claras y con más `grietas`: son lo que el ojo usa para medir la profundidad.
- **El contraluz afuera** va lejos (7 m o más), alto y con el cono muy abierto (150°): con 70° se ve el borde de la luz en la neblina y parece un faro.
- **Maderas** sin brillo (`rugosidad` +0,4, `especular` 0,15): si no, la viga parece un caño.
- **Piso**: montículos en varias escalas, miles de cascotes chicos, oscuros y unos pocos grandes (los claros y del mismo tamaño parecen papelitos), tablones a lo largo del camino y un plano de agua quieta apenas por encima de lo más bajo: la orilla la dibuja el propio suelo.
- **Figura**: `formas.figura`, más alta que una persona (2,1–2,2 m), sin rasgos, con la etiqueta `silueta` y `cerca:4.5`: al acercarse, ya no está.

## La cámara vieja (`M_Cinta`)
El clima `terror` la pone sola. En otro clima se suma desde la escena: `s['clima_cambios'] = json.dumps({'cinta': {}})`, y ahí mismo se le cambian valores: `{'cinta': {'Grano': .06}}`.

`terror` está medido para interiores. **Afuera** hace falta más luna: `{'sol': dict(lux=.50, temp=7200., dir=(-.55, -.5, -.67), ancho=2.)}` (el bloque `sol` se reemplaza entero, así que van los cuatro valores). Ejemplo: `ejemplos/calle_adobe.py`.

| | |
|---|---|
| `Curva` 0,10 | lente curva |
| `Blando`, `Corrido` | desenfoque general y color corrido hacia un lado, como en VHS |
| `Color` 0,2 | cuánto color queda |
| `Negro`, `Blanco` | hasta dónde bajan los negros y suben los blancos |
| `Grano` 0,045 | **bien visible: es lo que la persona pidió** («se veía tétrico»). La imagen de referencia tiene menos (equivale a 0,02): si se compara con números, va a dar más ruido, y está bien así |
| `Borde`, `Tinte` | viñeta y tono |

Va al final: si la escena no asusta sin la cinta, con la cinta tampoco. Conviene que el jugador pueda bajarla, y que no haya saltos ni destellos fuertes.

## Ajustar sin reimportar
`fotos.py` corre un Python entre foto y foto (`py=ajuste.py`). Así se prueban tres juegos de luces en una partida de dos minutos; después se pasa el que gana a la escena:
```bash
fotos.py Casona pruebas py=a.py a:.12,-1.55,1.62,.05,6,1.6,60 py=b.py b:.12,-1.55,1.62,.05,6,1.6,60
```
Los números sirven para encontrar el rumbo, porque el ojo se acostumbra a lo oscuro. La última palabra la tiene el gusto de la persona: en esta escena el grano «de más» era justamente lo que daba miedo.

## Que asuste jugando
- **Lo que se ve lejos, quieto, vale por diez persecuciones.** Mostrarla, sacarla, dejar el lugar vacío.
- El jugador camina lento y su linterna alumbra poco. Al apuntarla, la niebla devuelve la luz: ver más es ver menos.
- Mover una sola cosa entre dos visitas al mismo cuarto. No avisar.
- Un solo sobresalto fuerte en todo el juego, y no donde se espera.
- **Que la cara la busque el jugador.** La guía de la carreta (`pueblo.guia`) se detiene, se calla y gira solo la cabeza, despacio. Bajo el manto hay un negro sin nada. Si el jugador no hace nada, sigue de largo; si la alumbra, cae el manto, se ve un segundo y medio y la linterna se muere. Cuando vuelve la luz, no está. El susto es culpa suya, y eso lo hace peor.
- Orden que funciona: primero el silencio, un segundo de nada, después el movimiento. Nunca las tres cosas juntas.
- **La cara sale de lo negro.** En la primera versión la calavera se veía gris y no asustaba: la linterna alumbraba también la pared de atrás. Lo que lo arregló, todo a la vez en el instante en que cae el manto: se apagan las demás luces de la escena, el haz se cierra sobre la cara con el brillo repartido según la distancia (`juego_linterna.cerrar`) y la vista se acerca sola un par de segundos. Después todo vuelve a lo normal.
- La cara solo se muestra si la cabeza llegó a mirar al jugador. Desde atrás el cuello no alcanza, y alumbrarle la nuca no puede revelar nada.
- **Antes de mostrar, sugerir.** El manto cae sobre los cuernos, así que de lejos la silueta está mal y no se sabe por qué.
- Regla de oro: el lugar tiene que dar miedo **vacío**. Si no, falta luz, sonido o plano; no falta monstruo.

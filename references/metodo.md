# Método: de la idea al juego

Un juego explorable se arma por escenas, y cada escena pasa por las mismas etapas. El orden importa: cada etapa abarata la siguiente.

## 1. Mirar antes de hacer
- Pedí o buscá imágenes de referencia y **describí por escrito qué las hace funcionar**: de dónde viene la luz, qué tan oscuro es lo oscuro, qué colores hay, a qué altura está la cámara, qué objetos dan la escala, qué está gastado. Esa lista es el criterio para decir «quedó».
- Mirá las imágenes que mandó la persona cada vez que vuelvas a la escena, no solo la primera. Buena parte de los rehechos de este método vinieron de trabajar de memoria.
- Si una palabra es ambigua, preguntá. En Prisma «que recomiende encender la cámara» era la linterna, y «que parpadee el cubo» era solo un recuadro de atrás.

## 2. El plano
- Dibujá la planta con medidas antes de modelar: por dónde entra el jugador, qué ve primero, qué queda tapado, cómo vuelve. En lo liminal y en el terror, el recorrido es el guion.
- Alterná: angosto y ancho, bajo y alto, claro y oscuro. Un espacio grande impresiona porque se llega por uno chico.
- Medidas reales: puerta 0,90 × 2,10 m, techo 2,6–3 m, pasillo desde 1,2 m, escalón 17 × 29 cm, baranda 0,9 m. El jugador mide 1,92 m con cápsula de 76 cm: **un paso de menos de 90 cm se siente trabado**, y una puerta de menos de 2,05 m no lo deja pasar.
- Un secreto no puede parecer una puerta. Funciona algo que casi pasa por defecto del lugar (un único recuadro que titila, una mancha, un tablón corrido) y que se pueda descubrir mirando.

## 3. Bloques
- Volúmenes simples con la escala justa, cámaras y luces principales. Miralo con `blender/vistazo.py` (tarda segundos) y mostralo antes de detallar.
- Poné desde el principio `INICIO`, un `LUGAR_x` en cada sitio importante y dos o tres cámaras: con eso se prueba sola toda la vida del proyecto.

## 4. Formas de verdad
Ver [realismo.md](realismo.md). Lo que más cambia la impresión es la forma, no la textura.

## 5. Unreal
Ver [unreal.md](unreal.md). Una sola sesión corta del editor: importar, caminar y cerrar.

## 6. Mirar, corregir, repetir
- Capturas del juego real (`fotos.py`), con las mismas cámaras cada vez, al lado de la referencia (`comparar.py`).
- Anotá **los tres defectos que más se notan** y corregí esos. No diez.
- Terminó cuando la lista de la etapa 1 se cumple, no cuando se acabaron las ideas.

## 7. Probar jugando
Ver [pruebas.md](pruebas.md). Nunca digas «se llega» sin haberlo caminado: una prueba que teletransporta al jugador no ve el sillón que tapa la puerta.

## 8. Entregar
Capturas, qué cambió, qué quedó flojo dicho sin vueltas, y cómo jugarlo. Actualizá el `LEEME.md` del juego: pasos para rehacer todo, controles y créditos.

## Trabajo con la persona
- Decí en una línea qué estás haciendo cuando algo tarda; mostrá capturas apenas haya algo que valga la pena.
- Antes de gastar créditos (Tripo, imágenes, video) o descargar, decí cuánto cuesta o pesa y esperá el sí. Una generación, revisarla, y recién ahí otra.
- Si algo salió mal o una prueba no se hizo, decilo. En Prisma se dio por buena una entrada que no se podía caminar; se arregló, pero hubo que reconocerlo.
- Cuando dice «mejor como antes», volvé exactamente a lo de antes: guardá una copia antes de cada cambio grande.
- Si dice «acartonado», «geométrico» o «plástico», está hablando de la **forma y la luz**. Cambiar la textura no lo arregla.

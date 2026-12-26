# La cámara de un juego de terror en primera persona

Una cámara que solo gira con el mouse es un ojo flotando: no tiene miedo porque no tiene cuerpo. `juego/juego_camara.py` le pone el cuerpo, y viene prendida en todo proyecto nuevo.

## Lo que hace
| Técnica | Cuándo | Cuánto (al 100 %) | Para qué |
|---|---|---|---|
| Respirar | Quieto | ±0,2–0,4° de cabeceo, menos de 1 cm, 14 veces por minuto | Que la imagen nunca esté congelada |
| Pisar | Al caminar | 2–2,5 cm de alto, 2 apoyos por segundo; corriendo casi 4 cm y 3 | Peso. Va por **distancia recorrida**, no por reloj, y una pierna pisa más que la otra |
| Inclinarse | De costado, al girar | Hasta 1° | Inercia |
| Cabecear | Al arrancar, frenar o caer | Un resorte: se pasa apenas y vuelve | Que parar cueste |
| Miedo (0 a 1) | Algo anda cerca | Respira al doble de ritmo, tiembla fino, el campo se cierra un 7 % | El jugador se asusta con su propio cuerpo |
| Sobresalto | Un susto | 1–2° en medio segundo, y se apaga | El golpe. Una vez por susto |
| Mirada guiada | Algo se detiene a mirar | Hasta 12°/s; si la persona mueve el mouse, suelta | Que no se lo pierda, sin sacarle el control |
| Asomarse (Q, E) | Quieto o caminando | 30 cm y 8°; se frena a 14 cm de la pared | Mirar sin salir. La linterna acompaña |
| Media vuelta (X) | A pie | 180° en 0,4 s, con hundimiento | «Hay algo atrás» |

**M** cambia la intensidad: 100, 50 o 0 %.

## Cómo se pide
- `juego.json`: `"camara": 1.0` (intensidad general) y `"mano": 1.0` (cuánto tiembla la mano; 2 o 3 para una escena de cinta de video).
- En un evento: `F.volumen('EVENTO_Cerca', …, miedo=.35)` sube el miedo, que se va solo en medio minuto; `susto=.5` sacude.
- En un camino: `atrae=.8` guía la mirada cuando se detiene; `miedo=1` hace que asuste al acercarse (lo que lleva `para` ya lo hace).
- Desde código: `juego_camara.susto(.6)`, `juego_camara.asustar(.8)`.

## Por qué está hecha así
- **Entra por un modificador de cámara** (`unreal.CameraModifier` con `blueprint_modify_camera` escrito en Python). Cambia lo que se ve, no hacia dónde se apunta: la puntería no se corre, el mouse no se atrasa y la linterna, que va en la mano, no copia el cabeceo. Girar el componente de cámara no sirve: con `use_pawn_control_rotation` Unreal lo pisa en cada cuadro.
- **Ruido suave, no números al azar.** Cada eje con su propio ruido de Perlin: al azar vibra, con Perlin parece una mano.
- **La sacudida va al cuadrado** (el «trauma» de la charla *Juicing Your Cameras With Math*, GDC 2016): los sustos chicos casi no se notan y los grandes sí.
- **Nada de seno parejo.** Un paso perfecto parece una máquina: dos piernas distintas, respiración que sube más rápido de lo que baja.

## Límites
- El cabeceo y la sacudida marean a parte de la gente. Las guías de accesibilidad de Xbox (la 117) piden poder apagarlos: por eso está **M**, y al 0 % se prueba que no se mueva nada. En un juego que se publique va en el menú, junto con el campo de visión.
- Si se nota la técnica, está fuerte. Se tiene que extrañar cuando se apaga, no verse cuando está.
- La sacudida es para los sustos. Si tiembla siempre, el susto no tiene de dónde subir.
- Quitarle el control a la persona solo por segundos, y nunca mientras está moviendo el mouse.

## Lo que hacen otros
- **Resident Evil 7** pasó a primera persona para que el jugador no se sienta espectador, con ángulo cerrado y bordes oscuros, y movimiento lento. Sus cintas VHS se juegan como metraje encontrado. No hay valores publicados de su cámara: los de la tabla son nuestros, medidos jugando.
- **Outlast**: asomarse a los costados y mirar atrás mientras se corre.
- Sobre la falta de información: en la charla de GDC 2017, el equipo de RE7 cuenta que buscó en el primer Resident Evil de dónde venía el miedo, y era de no saber. Asomarse y no ver del todo sirve a eso.

## Cómo se prueba
`probar.py Escena camara` mide cada cosa en grados y centímetros. Pero el movimiento **no se juzga en fotos**: `grabar.py Escena guion.py salida.mp4` hace un video del juego de verdad (`ejemplos/guion_camara.py` recorre todas las técnicas). Miralo, y después que lo juegue la persona, que es la que se marea o no.

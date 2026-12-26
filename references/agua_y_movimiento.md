# Agua, nado y paso

## Caminar
2 m/s caminando y 3,8 apurado. Los 6 m/s de la plantilla de Unreal rompen cualquier atmósfera: el lugar parece chico y de juguete. En terror, bajar a 1,6 / 3,2.

## Nadar con física
`juego/juego_nado.py` apaga la gravedad de Unreal dentro del agua y suma sus propias fuerzas (peso, empuje de Arquímedes, pulmones que se comprimen, arrastre, masa añadida, brazadas por pulsos). Por eso se siente bien: cerca de la superficie se flota, a los 6 m empieza a hundir, y soltar las teclas no frena en seco.

Al armar un agua:
- Cubo `AGUA_nombre` cuya **tapa es la superficie** y que llega hasta el fondo. El terreno del fondo tiene que existir de verdad: se nada hasta ahí.
- Que no quede ninguna losa ni relleno escondido adentro.
- **Siempre una salida**: playa, rampa, escalera o borde a menos de 85 cm.
- `agua`: clara, laguna, lago, mar, pozo. Cambia color, turbidez y hasta dónde se ve.
- `tunel` y `superficie`: pasadizo lleno, con la superficie en otro lado. `aire`: bolsa de aire arriba.
- Un pasadizo oscuro lleva `AVISO` con `buceando`, que recomienda la linterna.

Para probar: `probar.py Escena aguas` cae, flota, toca fondo, sube y sale. Mirá las líneas `FALLA`.

## Por qué el agua es buena para el miedo
Quita la vista, el oído y la velocidad a la vez. Un pasaje que solo se cruza buceando a oscuras vale más que cualquier susto. Pero tiene que ser justo: que se vea por dónde salir y que nunca atrape.

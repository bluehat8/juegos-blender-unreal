# Recursos y licencias

| Fuente | Sirve para | Licencia |
|---|---|---|
| Poly Haven, ambientCG | texturas, muebles, plantas, cielos | CC0: libre, también para vender |
| Megascans (Fab) | paredes, pisos, telas, rocas | Licencia estándar de Fab: se usan **dentro** del juego; no se reparten sueltos |
| Sketchfab | objetos y plantas puntuales | Ver cada uno. CC BY obliga a dar crédito. Evitar NC (no comercial) y ND |
| xeno-canto, Freesound | aves, ambientes | Ver cada grabación |
| Tripo | personajes y objetos a pedido | Plan gratis: sin uso comercial |
| Contenido de Unreal | maniquí, perfiles IES | Solo en proyectos de Unreal |

- Las descargas con cuenta las hace la persona; pasarle los enlaces exactos y el tamaño. Antes de bajar cualquier cosa, decir qué, de dónde y cuánto pesa.
- Animales, gratis en Fab (Megascans): [pelaje de vaca](https://www.fab.com/listings/5b2dcde1-780b-420c-b470-f753e20eb6bd) → `PelajeVaca`, [cuero entero overo](https://www.fab.com/listings/060eb6a2-0298-4c3a-8251-b8fc4e1fc4a9) → `CueroOvero`, [cráneo](https://www.fab.com/listings/9d015984-3816-4289-b4c2-3680892a4aaf) en .glb → `Craneo` y además `P.CRANEO = ruta`. CC0 en ambientCG: [piel agrietada](https://ambientcg.com/view?id=Leather007) → `Piel`, [marfil](https://ambientcg.com/view?id=Ivory001A) → `Marfil` (cuernos, hueso). Con esos nombres, `pueblo.py` los usa solo.
- Una pieza única (una calavera, una máscara) se puede generar en Tripo: pedir **un solo objeto**, sin lo que se pueda hacer mejor a mano (los cuernos), decir el costo antes y no pasarle fotos de bancos de imágenes. Llega con medio millón de caras y solo el color: `cabeza_guia` la reduce. En el plan gratis no se puede usar en algo que se venda.
- Al llegar: `preparar_escaneo.py` y anotar autor, enlace y licencia en el `LEEME.md` del juego **ese mismo día**.
- Al repositorio van código y texto. Texturas, modelos, sonidos y el proyecto de Unreal, no (`scripts/revisar.py` lo controla).
- Mirar el tamaño real del modelo y sus triángulos antes de elegirlo: hasta 250 mil para algo único, hasta 60 mil si se repite.

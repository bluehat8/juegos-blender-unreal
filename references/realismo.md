# Que no se vea acartonado

Casi todo lo que se ve falso tiene la misma causa: es demasiado perfecto. En orden de impacto:

## 1. Forma
- **Nada recto ni repetido.** Paredes que ondulan 1–5 cm, horcones que se tuercen y se afinan, tablas combadas de largos distintos, tejas corridas. `formas.py` ya lo hace: `muro`, `tronco`, `tabla`, `tejas`, `paja`, `columna`, `cascote`.
- **Ningún canto vivo.** Todo borde real refleja una línea de luz. `duro` en la receta bisela los cantos (metros); `blando: [cuánto, cada cuánto]` los ondula.
- **Un animal es una sola piel.** Tubos pegados, uno por hueso, se ven de cartón apenas les da la luz. Se arman los huesos y músculos con óvalos, se funden con el modificador Remesh (vóxel de 8 a 9 mm), se alisan y recién ahí se hunden las cuencas y se arruga: `_piel` y `buey` en `blender/pueblo.py`. Las puntas de cada parte terminan finas y adentro del cuerpo; un corte plano a la vista delata todo.
- **El cuero va puesto como en el animal.** Un escaneo de cuero entero se mapea con su espinazo sobre el espinazo (distancia medida por la piel hacia los costados) y la costura en la panza: `_uv` y `tronco` en `pueblo.py`. Con proyección por caras, el pelo cambia de dirección de golpe y las manchas salen cortadas en cuadros. Dos trampas: lo que cuelga (la papada) también gasta cuero, si no el pelo sale estirado en rayas; y alrededor del recorte hay fondo de la foto, así que hay que leer el canal Alfa (`_bordes`) y volver hacia adentro al llegar al borde.
- **Antes de importar, mirá la textura puesta en Blender** (Workbench con color por textura, 10 segundos): estirones, costuras y fondos colados se ven ahí y no cuestan una sesión de Unreal.
- **Un manto se echa, no se modela.** Una capucha hecha por fórmula sobre dos cuernos parecía las orejas de Mickey; la misma tela dejada caer (`formas.velo`) convence sola. Para que tarde segundos: bultos simples para chocar, tela de unos 50 × 64 y afinarla después. Con las mallas de verdad pasaba de dos minutos.
- **Lo blando se simula.** Colchones, almohadones, mantas y cortinas salen de la simulación de tela de Blender, con hundimiento donde alguien se sentó, ribetes y pliegues desparejos. Un almohadón hecho con una caja redondeada siempre se ve de cartón. Ojo: la presión infla los paneles grandes como globos; va solo en piezas chicas.
- **Lo orgánico y lo complejo, escaneado.** Plantas, rocas, sillones, objetos de uso: un escaneo libre le gana a cualquier cosa hecha por código. Ver [recursos_y_licencias.md](recursos_y_licencias.md).
- **Espesor.** Una hoja de una sola cara delata el truco: respaldos, techos y puertas tienen canto.
- Quien esté cansado de ver detalles también se queja: a veces lo que da presencia es una **forma simple y enorme** (un cubo liso, una pared ciega).

## 2. Que cada pieza sea distinta
- Un tono propio por hebra, teja o tablón (`tonos`, `variacion`) y manchas grandes que cruzan varias piezas (`macro`).
- Al repetir un modelo: girarlo, escalarlo entre 0,85 y 1,2 y tener tres variantes de pose si es una figura.

## 3. Desgaste con motivo
La suciedad tiene causa: chorrea debajo de una ventana, se junta en los rincones, el repello se cae abajo por la humedad, el piso brilla donde se camina. Recetas: `mugre`, `descascarado` + `debajo`, `mojado`, `charcos`.

## 4. Luz
- **Cada luz sale de algo que se ve**: ventana, lámpara, candil, puerta. Una luz sin origen aplana todo.
- Dejá zonas oscuras de verdad entre una luz y otra. Si todo se ve, nada importa.
- En una fila de lámparas: algunas apagadas, una fallando, cada una con otra intensidad.
- Lúmenes y temperaturas reales: candil 10–15 lm a 1900 K, lámpara 400–800 lm a 2700 K, tubo 2500 lm a 4000 K, luna 0,2–1 lux a 6500–7500 K. Con valores reales, la exposición y los rebotes salen solos.
- Perfiles IES (`ies`: pantalla, campana, candil): la mancha de luz en la pared deja de ser un círculo perfecto.
- **Exposición casi fija** (mín. y máx. a menos de dos pasos). Con la automática abierta, el cuarto oscuro se aclara solo y se pierde el clima.
- Niebla sin luz propia: que la iluminen las lámparas. Se nota en los haces y en la profundidad, no en un velo gris.

## 5. Material
- Escala real: `metros` es cuánto mide un azulejo de la textura. Un piso de madera con tablas de 40 cm arruina la escala de todo el cuarto.
- La rugosidad vale más que el color. Casi nada es brillante parejo.
- `contraste` 0,2–0,4 para paredes pintadas con un escaneo manchado: si se tiñe con el contraste entero, las manchas quedan como mármol.
- Las telas llevan `tipo: tela`: el borde se aclara como en la tela de verdad.

## 6. Cámara, al final
Desenfoque de movimiento leve, algo de grano y viñeta. Nada de esto rescata una escena sin las cinco anteriores.

## Cómo encontrar lo que falla
Mirá la captura entrecerrando los ojos: lo primero que salta como mancha plana, borde recto largo o repetición es lo próximo a corregir. Después comparala con la foto de referencia a la misma altura de cámara.

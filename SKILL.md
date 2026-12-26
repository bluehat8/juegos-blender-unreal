---
name: juegos-blender-unreal
description: Hacer juegos explorables en primera persona con Blender y Unreal Engine desde cero hasta poder jugarlos - escenarios realistas, terror, espacios liminales, buceo con física real, personajes, sonido y pruebas automáticas. Trae scripts ya probados (crear el proyecto, generar casas de adobe, ranchos y terrenos, exportar, importar, luces, agua, linterna, capturas, caminar solo el mapa) y la lista de errores ya resueltos. Usala siempre que la persona quiera crear, ampliar, mejorar, probar o arreglar un juego, un escenario 3D, un cuarto o un recorrido en Blender o Unreal, aunque no nombre la skill - "quiero hacer un juego de una leyenda", "se ve acartonado", "quiero esta estética" con una imagen, "no puedo pasar por la puerta", "que se pueda nadar", "va lento". También para leyendas nicaragüenses (Chico Largo, la Carretanagua, el Cadejo, la Cegua, la Mocuana) y para la estética de cinta de terror.
---

# Juegos con Blender y Unreal

Todo esto salió de hacer un juego entero: qué funcionó, qué hubo que rehacer y los scripts que quedaron. La idea es que el próximo juego empiece donde terminó el anterior.

**Lo que se arma**: escenas hechas por código en Blender (con escaneos donde hace falta), exportadas con un formato que Unreal entiende solo, y un juego en primera persona donde se camina, se nada y se explora.

## Antes de empezar

1. ¿Hay un juego en marcha? Buscá `juego.json` en la carpeta y leé su `LEEME.md`. Seguí sus convenciones.
2. ¿Es nuevo? Preguntá solo lo que cambia el trabajo: qué historia o versión de la leyenda, qué imagen de referencia, y qué tiene que poder hacer el jugador. El resto decidilo vos y decilo.
3. Mirá las imágenes de referencia de verdad, y escribí en 5 a 8 líneas qué las hace funcionar (luz, oscuridad, color, altura de cámara, desgaste). Contra eso se compara todo.

## El camino

| Etapa | Qué | Leer |
|---|---|---|
| 1 | Referencias, historia y plano con medidas | [metodo.md](references/metodo.md) |
| 2 | Proyecto nuevo: `scripts/nuevo_proyecto.py`, `texturas_base.py`, `sonidos_base.py`; para un pueblo de noche, `sonidos_pueblo.py` | [unreal.md](references/unreal.md) |
| 3 | La escena en Blender, copiando un ejemplo de `ejemplos/`. Piezas sueltas en `blender/formas.py`; casas de adobe completas, tapias y carreta en `blender/pueblo.py` | [unreal.md](references/unreal.md), sección 2 |
| 4 | Que no se vea acartonada | [realismo.md](references/realismo.md) |
| 5 | Exportar, importar, caminar, fotografiar | abajo |
| 6 | Comparar con la referencia, corregir lo que más se nota, repetir | [realismo.md](references/realismo.md) |
| 7 | Agua, personajes, sonido | [agua_y_movimiento.md](references/agua_y_movimiento.md), [personajes.md](references/personajes.md), [sonido.md](references/sonido.md) |
| 8 | Probar jugando y entregar | [pruebas.md](references/pruebas.md) |

Según el pedido:
- **Terror, casa abandonada, imagen oscura con grano**: [estetica_terror.md](references/estetica_terror.md) y `ejemplos/casona_terror.py`.
- **Leyendas de Nicaragua**: [nicaragua.md](references/nicaragua.md), con fuentes, arquitectura, monte y sonidos, y `ejemplos/calle_adobe.py`: una cuadra colonial de noche con la Carretanagua pasando.
- **Que pase algo** (algo que se mueve, un sonido que se corta, un susto): eventos y caminos, sección 7 de [unreal.md](references/unreal.md).
- **Que la cámara dé miedo** (respira, pisa, tiembla, se asoma, da media vuelta): [camara.md](references/camara.md). Ya viene prendida.
- **Algo falla o se ve raro**: [errores.md](references/errores.md), buscando por síntoma, antes de investigar de cero.
- **Va lento o la PC se calienta**: [rendimiento_y_calor.md](references/rendimiento_y_calor.md).
- **Texturas, modelos o plantas**: [recursos_y_licencias.md](references/recursos_y_licencias.md).

## El ciclo de todos los días

Desde la carpeta que tiene `juego.json` (`SK` = la carpeta de esta skill; `PY` = el Python que trae Blender, que ya tiene numpy):

```bash
blender -b --factory-startup -P mi_escena.py                         # genera, exporta (exportar.exportar('Nombre')) y guarda Nombre.blend
blender -b Nombre.blend -P SK/blender/vistazo.py -- vistas           # segundos: ¿la forma y el encuadre están bien?
PY -X utf8 SK/scripts/sesion.py importar:Nombre caminar:Nombre       # abre Unreal una vez, importa, camina y lo cierra
PY -X utf8 SK/scripts/fotos.py Nombre capturas                       # el juego real, con su luz
blender -b --factory-startup -P SK/scripts/comparar.py -- ref.jpg capturas/x.png par.png
PY -X utf8 SK/scripts/probar.py Nombre aguas rutas linterna eventos revela camara pasos  # juega solo y dice qué falla
```

El vistazo va siempre antes de Unreal: un error de encuadre o de escala se ve en 5 segundos en vez de 4 minutos.

Cada script explica sus opciones en las primeras líneas. Leelas antes de escribir uno nuevo: probablemente ya esté.

## Lo que más cuesta aprender

- **«Acartonado» es forma y luz, no textura.** Bordes rectos, telas sin simular, repeticiones, luz que no sale de ningún lado.
- **Se mira en el juego, no en Blender.** La luz de Unreal es otra. Ninguna escena está lista sin captura del juego real mirada con atención.
- **Se camina antes de decir que se llega.** Las pruebas que mueven al jugador por el aire no ven el mueble que tapa la puerta.
- **Se cambia de a poco.** Tres defectos por vuelta. Reimportar solo lo que cambió (`importar:Nombre:materiales`) lleva segundos.
- **Una prueba que pasa no reemplaza a una foto.** Los bueyes «andaban y sonaban» midiendo dos centímetros. Antes de avisar que algo está listo, una foto de eso mismo en el juego.
- **La gráfica es de la persona.** Lo que necesite Unreal, en una sola tanda corta. Video, solo si lo pide: tarda minutos.
- **Un programa pesado a la vez, y cerrarlo al terminar.** Unreal abierto calienta la PC. Si ya estaba abierto, es de la persona: no tocarlo.

## Límites

- Nada de proyectos de Unreal en carpetas sincronizadas (OneDrive, Drive).
- Descargas, instalaciones y generaciones pagas: primero decir qué, de dónde, cuánto pesa o cuesta, y esperar el sí.
- A GitHub van código y texto; texturas, modelos, sonidos ajenos y `.uasset`, no. Correr `scripts/revisar.py` antes de subir.
- Nada titila más de tres veces por segundo.
- El Python del juego corre en el editor y con `-game`; para vender o repartir un `.exe` hay que pasarlo a Blueprint o C++. Avisarlo temprano.

## Cuando aprendas algo nuevo

Si un error costó más de una vuelta, agregalo a `references/errores.md` (síntoma, causa, arreglo) y, si se puede, resolvelo adentro del script. Es lo que hace que esta skill mejore con cada juego.

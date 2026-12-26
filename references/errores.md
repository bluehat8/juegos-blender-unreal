# Errores ya pagados

Buscá el síntoma. Lo que dice **[resuelto]** ya está dentro de los scripts: sirve para no romperlo al cambiarlos.

## Se ve mal
| Síntoma | Causa | Arreglo |
|---|---|---|
| Faltan techos o paredes vistos de un lado | Unreal no dibuja el revés de una cara | Materiales de dos caras y `double_sided` en los campos de distancia **[resuelto]** |
| Todo negro o a cuadros tras reimportar | Se borró y recreó un material maestro: sus instancias quedaron huérfanas | Nunca borrar maestros; vaciarlos y rehacerlos en su lugar **[resuelto]** |
| Relieve al revés, luz que viene de abajo | Normal de OpenGL (Megascans, Blender) leída como DirectX | `flip_green_channel` en las `_Normal`; las `_NormalDX` van sin tocar **[resuelto]** |
| Pasto o hojas negras | Fondo negro de la textura sin alfa, o Nanite con máscara | `texturas.Alfa` y material `hoja`; sin Nanite en esas mallas |
| Palmera o planta con brillo raro | Su normal usa la segunda UV | `uv_normal: 1` |
| Pared pintada que parece mármol | Escaneo manchado teñido con todo el contraste | `contraste` 0,2–0,4 |
| Imagen naranja | Balance de blancos por defecto con lámparas cálidas | `blanco` cerca de 5000 en interiores |
| Lo que alumbra la linterna sale blanco y sin detalle | Escena nocturna con exposición muy abierta; y al cerrar el haz, los mismos lúmenes se concentran | `juego_linterna.cerrar(ancho, brillo)` reparte los lúmenes; brillo según la distancia al cuadrado |
| Una tela negra se ve gris al alumbrarla de frente | La pelusa del material de tela devuelve luz | Bajar `pelusa` en la receta |
| Pantallas de lámpara grises | Emisión en 0–1 en vez de valores reales | `tipo: pantalla` con `nits` de verdad (10–80 en una escena nocturna) |
| Una habitación tiene la luz de otra | El SkyLight atraviesa paredes finas | Bajar `cielo` por zona con NIEBLA_x |
| Dos nieblas, una no aparece | Unreal dibuja una sola niebla de altura | Una sola, que cambia por zona **[resuelto]** |
| Un haz de sol no entra | La losa del techo tapa la claraboya | Abrir el hueco en la malla de verdad |
| El cielo queda borroso o cambia de detalle | Se transmite por partes | `never_stream` en el cielo **[resuelto]** |
| Rayas o rombos en la primera captura | Sombras a medio calcular | Repetir la misma vista antes de «arreglar» nada |
| Todo aparece doble en el origen | Quedaron en la escena las mallas unidas para exportar | Borrarlas al terminar **[resuelto]** |
| Costuras claras en un modelo pintado | Las texturas se mezclan con el fondo en los bordes de la UV | Dilatar el color 64 px fuera de cada isla |
| Una viga o tronco parece un caño de metal | Brillo parejo a contraluz | Madera vieja: `rugosidad` +0,2 a +0,4, `especular` 0,15–0,25, `contraste` 1,8 |
| La niebla tapa todo de blanco | Un foco fuerte con mucha `niebla` que cruza hacia la cámara | Bajar los lúmenes del foco y dar la neblina con otra luz, suave y encerrada en el cuarto del fondo |
| Algo enorme tapa la captura | Es el cuerpo del jugador, parado en INICIO | Se oculta al fotografiar **[resuelto]** |
| Cambié un valor de un material maestro y la imagen sale igual | Se editó `lib_unreal.py` mientras Unreal importaba, y el material viejo quedó anotado como al día | La versión ahora se calcula al cargar el archivo **[resuelto]**. Igual, no editar scripts durante una importación, y **medir la captura**: un cambio que no mueve ningún número no llegó |
| Dintel, cruz o repisa que no se ve en un muro | `muro` ondula y se traga lo que sobresale poco | Sacarlo 6 cm o más |
| Árbol con hojas flotando | `arbol` con pocas hojas | `hojas=0` (palo pelado) o más de 1500 |
| Huellas o cordones en serrucho en una calle que dobla | `terreno` hace cuadrículas rectas | Hacer la calle recta y doblar los vértices después (`calle_adobe.py`) |
| `unir`: piezas que faltan | Objetos recién creados en una colección nueva todavía no se seleccionan | **[resuelto]**: actualiza la vista y avisa si algo quedó suelto |
| Un cartel PNG sale gris | El mundo por defecto de Blender es gris | Fondo negro en el nodo Background **[resuelto]** |

## Se choca o se traspasa
| Síntoma | Causa | Arreglo |
|---|---|---|
| El jugador choca con aire o entra en la pared | Nanite choca contra una versión simplificada | Malla de choque al 100 % (`choque`) **[resuelto]** |
| Atraviesa una pared desde afuera o nadando | Choque de una sola cara | `double_sided_geometry` **[resuelto]** |
| Se traba en una puerta que se ve bien | Un filo vertical de 2–4 cm en el piso | Rampa. En el paso justo de una puerta, donde la cápsula roza los dos lados, 2,4 cm ya frenan; en lugar abierto se suben escalones de hasta 45 cm (una vereda de 17 cm, sin problema) |
| Camina sobre el agua | El volumen o la superficie tienen choque | Perfil NoCollision en agua, telas y plantas **[resuelto]** |
| No llega al fondo del agua | Rellenos o losas invisibles debajo | Probar con `probar.py … aguas`: dice a qué cota se frenó |
| No puede salir del agua | Borde a más de 85 cm, o pared | Escalera, rampa o playa |
| La puerta abierta tapa el paso | El giro no se probó con muebles puestos | Volver a correr `caminar` después de amueblar |
| Un lugar que «funcionaba» no se alcanza | La prueba teletransportaba | `caminar` recorre a pie desde INICIO |
| Una zona desaparece buceando | La caja de carga no llega hasta el fondo | Incluir la profundidad en `recorrido.cargar` |

## Unreal no hace caso
| Síntoma | Causa | Arreglo |
|---|---|---|
| `new_level` falla | El mapa ya existe | Cargarlo y vaciarlo **[resuelto]** |
| Las mallas cambian de nombre | Unreal les pone el nombre del archivo adelante; si hay una sola, usa solo el del archivo | Exportar siempre dos o más, y buscar por terminación **[resuelto]** |
| Un modelo entra como personaje | Detección automática del tipo | `automated_import_should_detect_type=False` **[resuelto]** |
| No encuentra algo recién importado | Registro sin actualizar | `scan_paths_synchronous` |
| Una opción vacía dispara la importación entera | `''` es falso en Python | Comparar con `is not None` |
| `recompile_material` falla sin ventana | `-nullrhi` no compila materiales | No recompilar ahí; se hace al abrir |
| Un script en el juego baja los cuadros | `set_editor_property` avisa al editor cada vez | `PropertyAccessChangeNotifyMode.NEVER`: de 10 ms a 0,5 ms **[resuelto]** |
| Cientos de errores al volver a una zona | Se guardaron actores de un nivel descargado | Validar antes de usar y volver a buscar **[resuelto]** |
| Un `.py` dentro del texto enviado se ejecuta como archivo | Python de Unreal mira si el texto termina así | Mandarlo con `exec(compile(open(...)))` **[resuelto]** |
| Material con error de sintaxis | Palabras reservadas de HLSL (`line`, `point`, `sample`), o `fract` | Otros nombres; `frac` |
| «Unreal ya está abierto» justo después de otra prueba | El juego tarda unos segundos en cerrarse | Los scripts esperan 25 s **[resuelto]** |
| Captura sin rebotes de luz | SceneCapture no usa Lumen | Juego real sin ventana, con `fotos.py` **[resuelto]** |

## Blender
| Síntoma | Causa | Arreglo |
|---|---|---|
| `Object of type float32 is not JSON serializable` | numpy, vectores y propiedades de Blender | `llano()` **[resuelto]** |
| `None` en `view_layer.objects` | Vista sin actualizar tras borrar | `view_layer.update()` y saltar los None |
| Importar muchas mallas tarda minutos (146 mallas: 7) | Cada malla se armaba tres veces, y el campo de distancia se calculaba dos | Nanite se anota sin avisar, el campo se calcula una sola vez y se guarda todo al final: bajó a 6 min. Si solo cambiaron luces o lugares, `importar:Escena:mapa` tarda segundos **[resuelto en parte]** |
| Exportar tarda minutos | Unir con operadores | Unir con numpy: de 4,5 min a 15 s **[resuelto]** |
| Costuras en una tela | Cada cara quedó suelta | Soldar por distancia antes de simular |
| Brazos deformes al animar | Se emparejan huesos por posición | Emparejar por nombre |
| En una prueba, el cuerpo salta varios metros solo | Se lo puso adentro del piso y Unreal lo saca a empujones | Buscar el suelo con un rayo y apoyarlo **[resuelto en prueba_juego.py]** |
| El personaje no sube a una vereda o un escalón bajo, aunque `max_step_height` alcance | La pieza tiene las caras hacia adentro: se ve bien, pero su tapa cuenta como techo | El exportador las da vuelta y avisa; `probar.py X pasos` busca pisos al revés **[resuelto]** |
| Un animal con esqueleto no se ve, pero la prueba lo encuentra, anda y suena | La animación llegó en metros y la malla en centímetros: al moverse mide 2 cm | Exportar huesos, malla y movimiento en centímetros (`scale_length` .01). La importación y la prueba miden ahora los huesos en movimiento **[resuelto en exportar.py, lib_unreal.py y prueba_juego.py]** |
| El mundo unido abre negro y el jugador cae para siempre | Unreal no lo guardó («Illegal reference to private object») y desde Python no avisa: la caja de carga se había creado adentro de la escena recién agregada, que pasa a ser el nivel actual | Crear las cajas antes de agregar escenas, mirar lo que devuelve `save_map`, volver a abrir y contar **[resuelto en unir_mapas.py]** |
| Una ruta da «bien» con 36 m/s | El jugador iba cayendo al vacío y la prueba solo medía x, y | Una caída a más de 15 m/s es falla, y sin piso al empezar también **[resuelto en prueba_juego.py]**. Un número imposible en una prueba que pasa es una falla |
| Una prueba falla solo si corre después de otra | La anterior dejó un evento disparado (la carreta pasando atrae la mirada) | Cada prueba arranca con `de_cero()` **[resuelto en prueba_juego.py]** |
| `unreal` no tiene `AudioMixerBlueprintLibrary` | En Python las bibliotecas pierden «Blueprint» del nombre | `unreal.AudioMixerLibrary` |
| El juego grabado cuadro por cuadro no tiene sonido, o sale corrido | El audio va con el reloj real | Lanzarlo con `-NonRealtimeAudio` y grabar con `start_recording_output`; el `.wav` solo se puede guardar dentro de `Saved/BouncedWavFiles` **[resuelto en grabar.py]** |
| En un video grabado cuadro por cuadro, los objetos van más rápido que el jugador | Los módulos usan el reloj real y el mundo va a paso fijo | `juego_base.FIJO = 1/30` mientras se graba **[resuelto en grabar.py]** |
| `x = algo.strips or otro` falla con una colección vacía de Blender | Una colección vacía cuenta como falsa | Preguntar con `hasattr` |

## Consola (Windows)
- `UnicodeEncodeError` con acentos: `python -X utf8` y `sys.stdout.reconfigure`.
- `tasklist` escribe en cp850; leerlo con `errors='replace'`.
- El Python de Blender trae numpy, pero no PIL ni scipy. Las imágenes se leen con `bpy`.
- Rutas absolutas en todo lo que corra Blender o Unreal.
- Una espera sin límite cuelga la sesión. Un registro viejo parece un éxito: borrarlo antes de empezar **[resuelto]**.

## Proceso
- Dos programas pesados a la vez (Unreal y un render) llenan 16 GB y todo se arrastra: uno por vez.
- Una prueba puede dejar el juego en otro estado (la linterna prendida) y hacer fallar a la siguiente: cada una empieza poniendo lo suyo en cero.
- No dejar que dos sesiones escriban los mismos archivos.
- Antes de rehacer algo por código, mirar qué hay en `Importar`: la persona pudo haberlo pedido en otra sesión. Una vez se modeló un buey entero con uno mejor ya generado en la carpeta de al lado.
- Si «algo raro» aparece en lo que hizo otra sesión, primero mirar si la persona lo pidió. Una vez se borró sangre que había pedido.

# De Blender a Unreal

Contenido: 1 archivos · 2 convenciones de la escena · 3 recetas de materiales · 4 climas · 5 importar · 6 mapa unido · 7 dentro del juego · 8 para publicar

Probado con Unreal 5.9 y Blender 5.3 en Windows. Con otra versión, corré primero la escena de prueba (`ejemplos/escena_prueba.py`) antes de meter trabajo propio.

## 1. Archivos
`scripts/nuevo_proyecto.py` deja todo listo:
- `<carpeta>/<Nombre>/` proyecto de Unreal. **Nunca adentro de OneDrive, Dropbox ni Drive**: son miles de archivos que cambian y se corrompen al sincronizar.
- `<carpeta>/Importar/` intercambio: `Escenas/`, `Texturas/`, `Sonidos/`, `Personaje/`, `registros/`.
- `juego.json` junto a las fuentes (.blend y scripts). Todos los scripts lo buscan en la carpeta actual y hacia arriba.

Campos de `juego.json`: `nombre`, `motor`, `blender`, `proyecto`, `importar`, `contenido`, `fps` (30), `gpu_max` (78 °C, corta la sesión), `paso` y `apuro` (cm/s), `rutas` (para probar) y `recorrido` (mapa unido). Hay uno completo en `ejemplos/juego.ejemplo.json`.

## 2. Convenciones de la escena
Metros, z arriba. Están completas al principio de `blender/exportar.py`; lo esencial:
- Cada **colección de primer nivel** es una zona. Lo que comparte zona y material se une en una sola malla.
- Propiedades del objeto: `modelo` (se guarda una vez y se repite), `puerta` y `radio`, `etiquetas`, `movil`, `sin_choque`, `sin_sombra`.
- Luces: `lumenes`, `temperatura`, `ies`, `radio`, `niebla` (cuánto ilumina la neblina), `etiquetas`.
- Vacíos: `INICIO`, `LUGAR_x`, y cubos `AGUA_x`, `SONIDO_A_x`, `NIEBLA_x`, `EXPOSICION_x`, `AVISO`.
- Escena: `clima`.

Los pasajes que tapan (matas, cables, telas) llevan `sin_choque`; si no, el jugador se enreda.

## 3. Recetas de materiales
En `materiales.json` (`{"NombreDelMaterial": {...}}`) o con `formas.receta()`. Colores en sRGB de 0 a 1, como se ven.

| Campo | Para qué |
|---|---|
| `tipo` | `superficie` (por defecto), `tela`, `modelo`, `hoja`, `emisivo`, `pantalla`, `vidrio`, `velo` |
| `escaneo` | nombre preparado con `preparar_escaneo.py`; usa `T_<Nombre>_Color/_Normal/_Roughness/_AO` |
| `color` | tono buscado. Con escaneo, tiñe sin perder el detalle; sin `color`, queda el del escaneo |
| `metros` | cuánto mide un azulejo de la textura |
| `contraste`, `relieve` | 1 = como el escaneo. Paredes pintadas: contraste 0,2–0,4 |
| `rugosidad` | con escaneo, se **suma** a la suya (−0,3 a 0,3); sin escaneo, es el valor |
| `metalico`, `especular` | |
| `variacion`, `macro`, `macro_rugosidad` | tono propio de cada pieza, manchas grandes de color y de brillo. `macro` se calcula en el mundo: en lo que se mueve va en 0, o las manchas se quedan quietas mientras la pieza pasa |
| `mugre`, `grietas`, `mojado`, `charcos`, `descascarado` + `debajo` | desgaste, de 0 a 1: la fracción de superficie que ocupa. `debajo` es el color bajo el repello |
| `duro` | bisel de los cantos, en metros |
| `blando` | `[cuánto, cada cuántos metros]` se ondula la forma |
| `suave` | grados: por debajo de ese ángulo, el sombreado se une |
| tela: `pelusa`, `tela` | borde claro y peso del modelo de tela |
| modelo y hoja: `texturas` | `{Color, Normal, ARM, Alfa}`, archivos dentro de `Importar/Texturas` |
| `tinte`, `uv_normal`, `traslucidez` | |
| emisivo y pantalla: `nits` | llama 3000; pantalla de lámpara 10–80; tubo 300–600 |
| vidrio y velo: `opacidad` | |

## 4. Climas
`noche_luna`, `atardecer`, `dia`, `terror`, `interior`. Definen sol o luna, cielo, exposición, balance de blancos y niebla. Los valores están en `CLIMAS`, en `unreal/lib_unreal.py`: para otro ambiente, copiar el más parecido y cambiar de a un valor. Zonas con otra luz: `NIEBLA_x` y `EXPOSICION_x`.

Para cambiar un clima solo en una escena, sin tocar `CLIMAS`: `s['clima_cambios'] = json.dumps({...})`, con las mismas claves (`sol`, `cielo`, `ev`, `sesgo`, `blanco`, `saturacion`, `niebla`, `cinta`). Cada bloque se reemplaza entero.

Cada `ev` es la exposición fija en EV100: noche con luna y un candil −1 a 1 (con −3 parece un atardecer), interior con lámparas 4 a 7, atardecer 8 a 11, pleno día 14.

## 5. Importar
```bash
blender -b Escena.blend -P blender/exportar.py -- Escena
python scripts/sesion.py importar:Escena caminar:Escena      # una sola apertura del editor
python scripts/sesion.py importar:Escena:materiales+mapa     # solo lo que cambió: segundos
python scripts/fotos.py Escena capturas                      # el juego real, sin ventana
```
- La primera vez abre lento (3 a 6 minutos: compila los sombreadores). Después, alrededor de uno.
- `sesion.py` se niega a abrir si Unreal ya está abierto: puede ser la persona jugando.
- Leé siempre el registro que imprime. Termina en `LISTO`; las líneas `FALTA` y `ATENCIÓN` son trabajo pendiente.

## 6. Mapa unido
`recorrido` en `juego.json` y `sesion.py unir`. Todas las escenas comparten las coordenadas de Blender, así que se diseñan ya en su lugar. Las cajas de `cargar` dicen desde dónde se ve o se pisa cada una: con margen, y hasta el fondo si se bucea.

Si se hicieron por separado, cada una en su origen, `recorrido.lugar` las acomoda al exportar: `"lugar": {"Casona": [-0.6, -7.5, 180]}` son x, y y giro. Así nadie rehace una escena para poder unirla. Falta abrir el paso de una a otra (un portón, una pared caída, un sendero) y probarlo caminando con `rutas`, de ida y de vuelta.

## 7. Dentro del juego
Los módulos de `juego/` se copian a `Content/Python` al crear el proyecto y corren solos: nado, ambiente (niebla por zona, puertas, lámparas que fallan, siluetas, llamas), linterna (F) y eventos. Si se mejora uno en la skill, hay que volver a copiarlo al proyecto.

**Eventos** (`juego_eventos.py`; ejemplo completo en `ejemplos/calle_adobe.py`):
- `F.camino('Carreta', puntos, velocidad=.85, arranca='Cerca', aparece=True, al_final='desaparece')`: lo que tenga `recorre='Carreta'` (piezas, luces, sonidos) anda por ahí. Se modela parado en el primer punto. `rueda=.62` hace girar una rueda; `paso=[15, 0, 1.25]` balancea una pata.
- Al camino se le puede pedir que se detenga y mire: `para=10.3, pausa=8., mira=85., revela='linterna'`. Las piezas llevan `gesto='capucha'` (gira y cae) y `gesto='cabeza'` (oculta hasta que la alumbran), las dos con el origen en el cuello. Se prueba con `probar.py X revela`, que necesita un `LUGAR_` a menos de 15 m con vista a la parada y delante de ella (si hay otro detrás, comprueba que desde ahí no se revele).
- `F.volumen('EVENTO_Cerca', x0, x1, y0, y1, z0, z1, apaga='A_Grillos', funde=.25)`: al entrar, corta o prende sonidos, muestra u oculta grupos de piezas, o arranca un camino. `tras='fin:Carreta'` encadena: primero lo uno, después lo otro.

- `andar='carreta'` en el camino: baches, ruedas que siguen su huella, caja que se tuerce, piezas flojas que llegan tarde y bueyes que se frenan con las patas bien puestas (`juego_carreta.py`). Los animales van con esqueleto; ver [personajes.md](personajes.md).

**La luz de la mano**: linterna, o candil con `"luz": "candil"` en `juego.json`. El candil alumbra 6 m, para todos lados, y obliga a acercarse; la llama se tumba al correr, se apaga en el agua, y cuando algo se revela se ahoga y se muere. `blender/candil.py` hace uno de lata o prepara uno descargado (`-- modelo.glb alto x y z`); después, importar el mapa.

**Aviso de la linterna**: necesita `T_Aviso`, que se hace con `blender -b --factory-startup -P SK/blender/cartel.py`. Sin esa imagen el aviso no aparece. Teclas: WASD, Mayús para apurar, Espacio, C o Ctrl para hundirse, F.

## 8. Para publicar
**Ese Python funciona solo en el editor y con `-game`, no en un juego empaquetado.** Alcanza para jugar en la propia PC, mostrar y grabar. Para entregar un `.exe` hay que pasar esa lógica a Blueprint o C++: las fórmulas están comentadas y se traducen tal cual. Decíselo a la persona apenas hable de publicar, no al final.

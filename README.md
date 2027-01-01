# Juegos con Blender y Unreal

Skill para Claude Code: todo lo aprendido haciendo un juego explorable en primera persona, lista para empezar el siguiente.

- **Método y guías** en [`references/`](references): realismo, estética de terror, agua, personajes, sonido, licencias, rendimiento y una tabla de errores ya resueltos.
- **Leyendas nicaragüenses** con fuentes, arquitectura y sonidos: [`references/nicaragua.md`](references/nicaragua.md).
- **Scripts probados** para crear el proyecto, armar escenas (con casas de adobe, ranchos, monte y una carreta), exportar, importar, disparar eventos, fotografiar y jugar solo el mapa.
- **Ejemplos**: un rancho con laguna para bucear, una casona colonial de terror y una cuadra de casas de adobe por donde pasa la Carretanagua.

## Instalar
```bash
git clone https://github.com/bluehat8/juegos-blender-unreal ~/.claude/skills/juegos-blender-unreal
```
Después, en Claude Code: «quiero hacer un juego sobre la Carretanagua».

## Hace falta
Windows, Blender 5.x y Unreal Engine 5.x. Probado con 5.3 y 5.9 en una GTX 1070 de 8 GB.

## Probar que anda
```bash
python scripts/nuevo_proyecto.py Prueba --carpeta D:/Prueba --fuentes D:/Prueba/Fuentes
cd D:/Prueba/Fuentes
python <skill>/scripts/texturas_base.py
python <skill>/scripts/sonidos_base.py
blender -b --factory-startup -P <skill>/ejemplos/escena_prueba.py
python <skill>/scripts/sesion.py importar:Prueba caminar:Prueba
python <skill>/scripts/fotos.py Prueba capturas
```
`python` es el que trae Blender (`Blender 5.x/5.x/python/bin/python.exe -X utf8`): ya tiene numpy.

## Qué no hay acá
Texturas, modelos ni sonidos de terceros: sus licencias no permiten repartirlos sueltos. Las guías dicen de dónde bajarlos y `blender/preparar_escaneo.py` los acomoda.

## Licencia
[MIT](LICENSE)

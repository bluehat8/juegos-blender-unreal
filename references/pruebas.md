# Pruebas

| Qué | Con qué | Tarda |
|---|---|---|
| ¿Se entiende la forma? | `blender -b X.blend -P blender/vistazo.py -- carpeta` | segundos |
| ¿Se llega a pie a todos lados? | `sesion.py caminar:X` | 1 min |
| ¿Se ve como la referencia? | `fotos.py X carpeta` y `comparar.py` | 2–4 min |
| ¿Se nada, se toca fondo y se sale? | `probar.py X aguas` | 2–4 min |
| ¿Se puede hacer el recorrido entero? | `probar.py X rutas` | lo que dure |
| ¿Anda la luz de la mano (linterna o candil) y su aviso? | `probar.py X linterna` | 1 min |
| ¿Lo que se detiene a mirar sigue de largo, o muestra la cara si lo alumbran? | `probar.py X revela` | 1–2 min |
| ¿Cada paso suena cuando la vista baja, y con el sonido del piso que se pisa? | `probar.py X pasos` | 1 min |
| ¿La cámara respira y pisa sin pasarse, no atraviesa paredes y al 0 % queda quieta? | `probar.py X camara` | 1 min |
| ¿Se disparan los eventos y se mueve lo que tiene que moverse? | `probar.py X eventos` | 1–2 min |

- `caminar` avisa rendijas del piso. Las que caen al vacío se arreglan; entre muebles no importan.
- Después de amueblar, plantar o abrir una puerta, volver a caminar. Lo que más tapó pasos en Prisma fueron cosas agregadas después: tres macetas y dos sillones.
- Con el juego en marcha, leer también los errores del registro (`Saved/Logs`): un script que falla en cada cuadro se nota poco y rompe todo.
- Sin verificar por script: sonido, sensación del mando, pantalla completa. Pedírselo a la persona, con una lista corta de qué mirar.
- Destellos: ninguna luz ni pantalla pasa de tres por segundo. Más puede provocar crisis en personas con epilepsia.

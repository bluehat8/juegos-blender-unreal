# Sonido

En estos juegos el sonido es la mitad del miedo y cuesta una tarde. Regla: **primero el silencio de un lugar, después lo que lo rompe**.

- `scripts/sonidos_base.py` hace por código, sin licencias que cuidar: dron grave, viento, grillos, lago, cascada, bajo el agua, zumbido eléctrico, carreta, chapuzón, clic de linterna y el golpe de la revelación (`A_Revela`). Son un buen punto de partida; se mejoran con grabaciones.
- Cada zona tiene su **cama** (cubo `SONIDO_A_x`, con `volumen` y `caida`). Al cruzar una puerta tiene que cambiar: es lo que hace sentir que se entró en otro lado.
- Música tipo *backrooms*: un acorde largo, desafinado apenas (±8 centésimas), con filtro bajo y soplido de cinta. Baja mucho y sin melodía reconocible.
- Los sonidos puntuales (una puerta lejos, un golpe) van espaciados al azar entre 40 y 120 s. Con ritmo fijo, el jugador los aprende.
- **Cortar un sonido asusta más que agregar uno**: los grillos que se callan cuando hay algo cerca. Se hace con un evento: `F.volumen('EVENTO_Cerca', …, apaga='A_Grillos', funde=.25)`, y más tarde otro con `enciende`.
- Un sonido puede ir pegado a algo que se mueve, o moverse solo, sin nada visible: `F.volumen('SONIDO_A_Carreta', …, recorre='Eco')`.
- Bajo el agua se apaga todo lo agudo y quedan el cuerpo y las burbujas **[ya incluido]**.
- Los bucles se cosen con fundido cruzado; escuchá el empalme.

## Pasos
`juego/juego_pasos.py` los hace sonar solos: tierra, piedra y madera, cuatro de cada uno (`A_Paso_<Piso>_1` a `4`, hechos por `sonidos_base.py`).

- **Los dispara la cámara, no un reloj**: suenan en el cuadro en que la vista llega abajo. Con un temporizador aparte, a los pocos segundos el oído y el ojo se separan y el cuerpo deja de sentirse propio.
- El piso se reconoce por el nombre del material («Tablazon» es madera, «Vereda» es piedra; lo que no se reconoce, tierra). Se fuerza con `pisa='Madera'` en la receta.
- Nunca suena el mismo dos veces seguidas, el tono y el volumen varían apenas, y una pierna pisa más fuerte.
- Al parar, el otro pie se junta. Es un detalle mínimo y se extraña si falta.
- Volumen general: `pasos` en `juego.json` (1 = normal, 0 = sin pasos). Más bajos que los grillos: el jugador tiene que poder dudar si el paso que oyó fue suyo.
- Para reemplazarlos por grabaciones, dejá los `.wav` con el mismo nombre en `Importar/Sonidos` y corré `importar:Escena:mapa`.

Las pruebas automáticas corren sin sonido: hay que escucharlo jugando, y decirle a la persona que eso no se verificó.

# Sonido

En estos juegos el sonido es la mitad del miedo y cuesta una tarde. Regla: **primero el silencio de un lugar, después lo que lo rompe**.

- `scripts/sonidos_base.py` hace por código, sin licencias que cuidar: dron grave, viento, grillos, lago, cascada, bajo el agua, zumbido eléctrico, chapuzón, clic de linterna y el golpe de la revelación (`A_Revela`). Son un buen punto de partida; se mejoran con grabaciones.
- Cada zona tiene su **cama** (cubo `SONIDO_A_x`, con `volumen` y `caida`). Al cruzar una puerta tiene que cambiar: es lo que hace sentir que se entró en otro lado.
- Música tipo *backrooms*: un acorde largo, desafinado apenas (±8 centésimas), con filtro bajo y soplido de cinta. Baja mucho y sin melodía reconocible.
- `scripts/sonidos_pueblo.py` hace la carreta pieza por pieza y una noche de pueblo nicaragüense. Tarda medio minuto.
- Los sonidos puntuales (una puerta lejos, un golpe) van espaciados al azar entre 40 y 120 s. Con ritmo fijo, el jugador los aprende.
- **Cortar un sonido asusta más que agregar uno**: los grillos que se callan cuando hay algo cerca. Se hace con un evento: `F.volumen('EVENTO_Cerca', …, apaga='A_Grillos', funde=.25)`, y más tarde otro con `enciende`.
- Un sonido puede ir pegado a algo que se mueve, o moverse solo, sin nada visible: `F.volumen('SONIDO_A_Carreta', …, recorre='Eco')`.
- Bajo el agua se apaga todo lo agudo y quedan el cuerpo y las burbujas **[ya incluido]**.
- Los bucles se cosen con fundido cruzado; escuchá el empalme.

## Una noche que no sea genérica
Un fondo en bucle con grillos y viento suena a banco de sonidos. Un lugar se reconoce por **qué** se oye, **desde dónde** y **cómo reacciona**:
- **Lo propio del lugar**: en un pueblo de Nicaragua, el pocoyo en el camino, el perrozompopo en la pared, las ranas túngara del charco, tejas que chocan con el viento, un rosario detrás de una puerta, una campana rajada.
- **Cada cosa desde su punto**, de vez en cuando: `F.volumen('VOZ_Perro_lejos', x0, x1, …, suena='A_Perro', cada='26 70')` (`juego/juego_noche.py`). Elige una variante distinta cada vez. Con distancia (`alcance='Lejos'`, 160 m) llegan sin agudos.
- **Que reaccione**: `calla=3.4` en un `SONIDO_` lo corta en seco si el jugador se arrima (los que rezan se dieron cuenta). `sigue=True, atras=True` hace que algo camine en el techo solo a su espalda; con `veces=4` no se gasta.
- **El silencio, de golpe y todos a la vez**: primero ladran todos los perros, después nada (`EVENTO_` con `calla='noche'` y otro encadenado que apaga las camas). Lo que asusta es ese corte; lo que viene, viene en el silencio.

## Algo que pesa
Un bucle «de carreta» pegado a un modelo suena a cartón aunque la grabación sea buena, porque no coincide con lo que se ve. Se separa en una cama baja (la rueda moliendo tierra) y golpes sueltos que **dispara el movimiento** (`juego/juego_carreta.py`): la pezuña cuando apoya, el golpe cuando la rueda cae en el bache, la cadena un instante después, el eje seco que chilla una vez por vuelta.
- Hecho por código, lo creíble sale de cuerpos que resuenan (madera, teja, hierro) excitados por tirones o golpes. Un tono puro siempre suena a aparato.
- **Con grabaciones es mejor.** `scripts/grabaciones.py` corta solo las que la persona baje a `Importar/Grabaciones` y reemplaza estas piezas. Adentro está la lista probada de Freesound, toda CC0: una carreta de bueyes, un *carro de boi*, cadenas, perros de noche en un pueblo, un pocoyo.

## Pasos
`juego/juego_pasos.py` los hace sonar solos: tierra, piedra y madera, cuatro de cada uno (`A_Paso_<Piso>_1` a `4`, hechos por `sonidos_base.py`).

- **Los dispara la cámara, no un reloj**: suenan en el cuadro en que la vista llega abajo. Con un temporizador aparte, a los pocos segundos el oído y el ojo se separan y el cuerpo deja de sentirse propio.
- El piso se reconoce por el nombre del material («Tablazon» es madera, «Vereda» es piedra; lo que no se reconoce, tierra). Se fuerza con `pisa='Madera'` en la receta.
- Nunca suena el mismo dos veces seguidas, el tono y el volumen varían apenas, y una pierna pisa más fuerte.
- Al parar, el otro pie se junta. Es un detalle mínimo y se extraña si falta.
- Volumen general: `pasos` en `juego.json` (1 = normal, 0 = sin pasos). Más bajos que los grillos: el jugador tiene que poder dudar si el paso que oyó fue suyo.
- Para reemplazarlos por grabaciones, dejá los `.wav` con el mismo nombre en `Importar/Sonidos` y corré `importar:Escena:mapa`.

Las pruebas automáticas corren sin sonido: hay que escucharlo jugando, y decirle a la persona que eso no se verificó.

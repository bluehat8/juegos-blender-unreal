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

Las pruebas automáticas corren sin sonido: hay que escucharlo jugando, y decirle a la persona que eso no se verificó.

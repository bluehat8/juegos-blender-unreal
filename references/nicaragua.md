# Leyendas nicaragüenses: material para el juego

Reunido el 25-12-2026. Las leyendas tienen versiones distintas según el lugar y quien las cuenta: **que la persona elija la suya**, o la que le contaron en su casa. Lo marcado (?) no está verificado: confirmarlo antes de ponerlo en el juego.

## Cuál da para qué juego

| Leyenda | Lugar | Qué permite jugar | Fuentes |
|---|---|---|---|
| **Chico Largo** | Laguna de Charco Verde, Ometepe | Pacto por riqueza; las almas terminan convertidas en ganado; una ciudad encantada bajo la laguna. En otra versión es un antiguo guardián de la tumba del cacique Nicarao. **La que mejor usa el buceo**: el fondo de la laguna es otro mundo | [La Prensa](https://www.laprensani.com/2001/05/27/departamentales/802804-ometepe-un-paraso-fantasioso), [revista Raíces, UNAN](https://revistas.unan.edu.ni/index.php/Raices/article/view/1144), [nicaragua.com](https://www.nicaragua.com/blog/discover-chico-largo) |
| **La Carretanagua** | Calles de pueblo, de noche | Carreta de bueyes fantasma; se la oye mucho antes de verla. Se la vincula con las caravanas de la Conquista. Juego de **oído y escondite**: apagar la luz y esperar a que pase | [Univ. de Arizona](https://clas.arizona.edu/sites/default/files/Nicaragua_Language%20Arts_La%20Carretanagua%20%28in%20spanish%29.docx); el clásico es Enrique Peña Hernández, *Folklore de Nicaragua* (Masaya, 1968) |
| **La Mocuana** | Cueva cerca de La Trinidad y Sébaco | Hija de cacique que reveló el tesoro a un conquistador. Cueva, antorcha de ocote, camino a la vera de la Panamericana | [nicaragua.com](https://www.nicaragua.com/regions/esteli-region/la-trinidad), [Southworld](https://www.southworld.net/?p=50622) |
| **El Barco Negro** | Lago Cocibolca, entre Granada y San Carlos | Un barco maldito que navega para siempre con las velas podridas. Un solo escenario, encierro y agua. Versión de Pablo Antonio Cuadra: es literatura con autor, no copiar su texto | [MINED](https://www.mined.gob.ni/biblioteca/wp-content/uploads/2024/09/CARTILLA-PRIMA-14-de-dic.pdf), [La Prensa](https://www.laprensani.com/2014/07/05/cultura/201899-leyendas-de-suspenso) |
| **El Padre sin Cabeza** | León Viejo, hacia 1550 (?) | Iglesia y ruinas; una figura a contraluz en una puerta. La que mejor va con la estética de cinta de terror | [Univ. de Arizona](https://clas.arizona.edu/sites/default/files/Nicaragua_Language%20Arts_El%20Padre%20Sin%20Cabeza%20%28in%20spanish%29.docx), [USC](https://folklore.usc.edu/el-padre-sin-cabeza-the-headless-priest/) |
| **Coronel Arechavala** | León, Calle Real | Militar real, muerto en 1823, que cabalga de noche. Sus descendientes discuten la leyenda: tratarlo con cuidado o cambiar el nombre | [La Prensa](https://www.laprensani.com/2018/01/21/suplemento/la-prensa-domingo/2363343-la-verdadera-historia-de-joaquin-arechavala) |
| **El Punche de Oro** | Sutiaba y Poneloya, León | Cangrejo de oro gigante que guarda un tesoro; se lo une a la muerte del cacique Adiac. Pertenece a una comunidad indígena viva: respeto y, si se publica, consulta | [La Prensa](https://www.laprensani.com/2000/09/04/nacionales/746991-el-tamarindn-escenario-de-leyendas), [Archivalia, UNAN-León](https://revistas.unanleon.edu.ni/index.php/archivalia/article/download/893/1517/4351) |
| **La Cegua** | Montes y caminos | Mujer que se aparece a los hombres que andan de noche. Va mejor como presencia dentro de otra historia | [nicaragua.com](https://www.nicaragua.com/culture/folklore), [CIALC-UNAM](https://rilzea.cialc.unam.mx/jspui/bitstream/CIALC-UNAM/A_CA922/1136/CA81_129.pdf) |
| **El Cadejo** | Caminos | Perro espiritual, uno blanco que protege y uno negro que persigue. Sirve de **guía sin texto en pantalla** | [Wikipedia](https://en.wikipedia.org/wiki/Cadejo) |

### La Carretanagua, para jugar
Detalles que cambian según quién la cuenta, sacados de búsquedas y no de leer cada fuente entera: elegir una versión con la persona y contrastarla con el libro o con gente del lugar.
- **Bueyes en los huesos**, con las costillas a la vista. Uno negro y el otro overo (se le atribuye a Eduardo Zepeda Henríquez, *Mitología nicaragüense*); en [otra versión](https://www.meer.com/es/63372-cuentos-tradicionales-nicaraguenses), uno negro y el otro blanco.
- **No pasa las esquinas**: no puede cruzar las cruces de las calles; se calla al llegar y se la oye en la calle de al lado. Es la mejor regla de juego de todas: la persona aprende que las esquinas la salvan, y que el silencio es lo peligroso.
- **Quién la guía**: un esqueleto en [un relato recogido por USC](https://folklore.usc.edu/la-carreta-nagua-the-witch-wagon/); en otras, no se dice. En el ejemplo es una figura con manto que se detiene en la esquina, justo cuando calla, y mira. Si la alumbran, abajo hay una calavera con cuernos de carnero (los cuernos son nuestros, no de la leyenda: `carreta(..., cuernos=False)` los saca).
- **Qué anuncia**: que alguien del barrio va a morir. Por eso las puertas trancadas y nadie en la calle.
- **De dónde viene**: se la suele vincular con las carretas de la Conquista que se llevaban indígenas presos. Es dolor real: contarlo con respeto, no como adorno. ([Univ. de Arizona](https://clas.arizona.edu/sites/default/files/Nicaragua_Language%20Arts_La%20Carretanagua%20%28in%20spanish%29.docx))
- **Dónde**: León (barrio Sutiaba), Granada, Masaya.

`ejemplos/calle_adobe.py` ya la tiene andando: los grillos se callan, pasa por la calle que cruza, se apaga en la esquina y vuelve a oírse, sola, por la calle donde está el jugador.

Se pueden cruzar: el cadejo blanco que guía, la carreta que obliga a esconderse y la laguna como destino.

## El lugar
- **Casas**: adobe y taquezal (armazón de madera relleno de barro y piedra) con techo de teja en León y Granada ([estudio](https://www.camjol.info/index.php/arquitectura/article/view/11145)). El taquezal se prohibió en Managua tras el terremoto de 1972 ([tesis](https://repositum.tuwien.at/retrieve/10041)): si la historia pasa en Managua, el año cambia todo. En el Caribe, casas de madera sobre pilotes ([artículo](https://biblat.unam.mx/en/revista/arquitectura-managua/articulo/vivienda-vernacula-palafitica-mayangna-y-miskitu-de-nicaragua)).
- **Casona colonial**: patio al medio, corredor con pilares, cuartos en fila que se comunican, muros de 60–90 cm, techos altos. Ese muro grueso da puertas profundas y oscuras.
- **Rancho**: horcones, techo de palma, piso de tierra (?).
- **Monte**: bosque seco del Pacífico. Seis meses verde y seis meses pelado: en verano las ramas sin hojas y el suelo de hojarasca dan más miedo que la selva.
- **Suelo**: ceniza y piedra volcánica negra en Ometepe y Masaya.
- **Árboles** (?): ceiba, guanacaste, genízaro, jícaro, madroño.

## Cómo suena
- El **pocoyo** (*Nyctidromus albicollis*): silba al anochecer y en noches de luna, y le brillan los ojos con la linterna ([ficha](https://nationalzoo.si.edu/node/9447), [grabaciones](https://xeno-canto.org/11701), revisar la licencia de cada una). Es el sonido que ubica al jugador en Nicaragua en tres segundos.
- Grillos, ranas en época de lluvia, perros lejos, viento en la palma seca, radio AM mal sintonizada, eje de carreta sin engrasar.

## Cómo se ve la noche
Luna o candil, nada más. Candil de kerosén (12 lm, 1900 K; hasta 45 si es la única luz del cuarto y no alcanza), fogón, ocote, y adentro de la casa el rayo de luna por la teja rota. Un foco pelado de 40 W si hay luz eléctrica.

## Con respeto
- Contar la leyenda desde adentro, con el habla nicaragüense (voseo; que la persona revise cada diálogo), no como postal.
- Los pueblos indígenas no son «lo siniestro». En la mayoría de estas leyendas la herida es la Conquista: ahí está la fuerza de la historia.
- Anotar en los créditos de qué versión y de qué fuente salió.

# Unreal ejecuta este archivo al abrir el proyecto (va en Content/Python). Cada módulo corre en cada cuadro mientras se juega.
# OJO: Python solo existe en el editor y con -game. Un juego empaquetado (.exe) no lo lleva: antes de publicar, hay que pasar esto a Blueprint o C++.
import juego_base, juego_nado, juego_ambiente, juego_eventos, juego_camara, juego_noche
for m in (juego_nado, juego_ambiente, juego_base.luz_de_mano(), juego_eventos, juego_camara, juego_noche):
    m.iniciar()

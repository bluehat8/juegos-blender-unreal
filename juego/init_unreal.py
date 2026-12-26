# Unreal ejecuta este archivo al abrir el proyecto (va en Content/Python). Cada módulo corre en cada cuadro mientras se juega.
# OJO: Python solo existe en el editor y con -game. Un juego empaquetado (.exe) no lo lleva: antes de publicar, hay que pasar esto a Blueprint o C++.
import juego_nado, juego_ambiente, juego_linterna, juego_eventos, juego_camara
for m in (juego_nado, juego_ambiente, juego_linterna, juego_eventos, juego_camara):
    m.iniciar()

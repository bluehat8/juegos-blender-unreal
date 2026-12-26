# Rendimiento y calor

Unreal exige la placa de video al máximo aun quieto. En una PC con poca refrigeración o fuente justa, eso termina en apagones o en USB y monitor que se desconectan: pasó.

- Sesiones cortas: `sesion.py` abre, trabaja y cierra. No dejar el editor abierto «por si acaso».
- Límite de 30 cuadros y calidad Alta, no Máxima.
- **No desactivar** la opción que baja el consumo cuando el editor está en segundo plano, ni para sacar una captura.
- `gpu_max` corta la sesión si la placa se pasa. Mirá la máxima que informa cada script; más de 75 °C sostenidos es señal de parar.
- Un programa pesado a la vez: Unreal, un render de Blender o una prueba. Con 16 GB, dos juntos hacen que todo se arrastre.

## Si el juego va lento, en este orden
1. Resolución interna: 60–70 % con TSR casi no se nota y es lo que más rinde.
2. Luces con sombra: que se superpongan pocas; `sin_sombra` en las de relleno.
3. `radio` de cada luz ajustado al cuarto.
4. Python por cuadro: menos de 1 ms.
5. Piezas repetidas en una sola instancia (automático desde 8 iguales).
6. Hojas y pasto lejos: menos y más grandes.

Referencia: una GTX 1070 de 8 GB mantiene 30 cuadros a 1080p al 60 %.

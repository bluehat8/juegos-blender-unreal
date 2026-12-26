"""Texturas auxiliares que usan los materiales maestros: blanco, normal plana, olas y cáusticas. Se hacen por cuenta, sin descargar nada.
  python texturas_base.py            (necesita numpy: sirve el Python que trae Blender)
"""
import struct
import sys
import zlib
from pathlib import Path
import numpy as np


def png(ruta, a):
    """Escribe un PNG de 8 bits con a en 0..1, en gris (h,w) o en color (h,w,3)."""
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    h, w = a.shape[:2]
    b = np.c_[np.zeros((h, 1), np.uint8), a.reshape(h, -1)].tobytes()
    c = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    Path(ruta).write_bytes(b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0 if a.ndim == 2 else 2, 0, 0, 0)) + c(b'IDAT', zlib.compress(b, 6)) + c(b'IEND', b''))


def olas(n, cuantas, kmax, p, semilla):
    """Superficie periódica (se repite sin costura) hecha de olas en todas las direcciones. Devuelve altura y pendientes."""
    r = np.random.default_rng(semilla)
    x = (np.arange(n) + .5) / n
    X, Y = np.meshgrid(x, x)
    H, GX, GY = (np.zeros_like(X) for _ in range(3))
    while cuantas:
        kx, ky = r.integers(-kmax, kmax + 1, 2)
        k2 = int(kx * kx + ky * ky)
        if k2 < 4:
            continue
        a, f = k2 ** -p, 2 * np.pi * (kx * X + ky * Y) + r.uniform(0, 2 * np.pi)
        H += a * np.sin(f)
        GX += a * 2 * np.pi * kx * np.cos(f)
        GY += a * 2 * np.pi * ky * np.cos(f)
        cuantas -= 1
    return H, GX, GY


def nube(n, kx, ky, p, s):
    """Ruido periódico; kx y ky estiran la mancha. Sale repartido parejo de 0 a 1: el umbral x cubre exactamente esa parte de la superficie."""
    r, f = np.random.default_rng(s), np.fft.fftfreq(n, 1 / n)
    k = np.hypot(f[None, :] / kx, f[:, None] / ky)
    e = np.where(k > 0, np.maximum(k, 1.) ** -p, 0)
    x = np.fft.ifft2(np.fft.fft2(r.standard_normal((n, n))) * e).real
    o = np.empty(n * n)
    o[np.argsort(x.ravel())] = np.linspace(0, 1, n * n)
    return o.reshape(n, n)


def manchas(n=1024):
    # Rojo: manchas de borde quebrado (pintura que se cae). Verde: chorreaduras verticales. Azul: charcos, de borde más suave.
    return np.stack([nube(n, 2., 2., 1.75, 1), nube(n, 14., .8, 1.6, 2), nube(n, 1.6, 1.6, 2.6, 3)], -1)


def grietas(n=1024):
    # Repello viejo: grietas finas, poros y lomos de cuchara. Sale como normal (OpenGL).
    a, b, c, d = nube(n, 1., 1., 1.9, 5), nube(n, 1.4, 1.4, 1.7, 6), nube(n, 1., 1., 1.15, 7), nube(n, 2., 2., 2.6, 8)
    raja = np.exp(-(np.abs(a - .5) / .006) ** 2) * (d > .45) + .7 * np.exp(-(np.abs(b - .5) / .005) ** 2) * (d < .40)
    h = .55 * c + 1.1 * d - 1.5 * raja - .8 * np.clip((nube(n, 1., 1., .7, 9) - .93) / .07, 0, 1)
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)), (np.roll(h, -1, 0) - np.roll(h, 1, 0))
    k = .34 / np.sqrt((gx ** 2 + gy ** 2).mean())
    N = np.stack([-gx * k, gy * k, np.ones_like(h)], -1)
    return N / np.linalg.norm(N, axis=-1, keepdims=True) * .5 + .5, raja


def hacer(D):
    D = Path(D)
    D.mkdir(parents=True, exist_ok=True)
    png(D / 'T_Blanco.png', np.ones((8, 8, 3)))
    png(D / 'T_BlancoLineal.png', np.ones((8, 8)))
    png(D / 'T_NormalPlano.png', np.ones((8, 8, 3)) * [.50196, .50196, 1])
    H, GX, GY = olas(512, 60, 14, .95, 3)
    k = .22 / np.sqrt((GX ** 2 + GY ** 2).mean())
    N = np.stack([-GX * k, GY * k, np.ones_like(H)], -1)
    png(D / 'T_AguaNormal.png', N / np.linalg.norm(N, axis=-1, keepdims=True) * .5 + .5)
    # Cáusticas con óptica real: los rayos se refractan en las olas y se acumulan en el fondo.
    n, m = 1024, 2
    _, GX, GY = olas(n * m, 42, 9, .85, 9)
    d, x = .0105 * .62 * (1 - 1 / 1.333), (np.arange(n * m) + .5) / (n * m)
    X, Y = np.meshgrid(x, x)
    cx, cy = (((X - d * GX) % 1) * n).astype(int).ravel(), (((Y - d * GY) % 1) * n).astype(int).ravel()
    I = np.bincount(np.minimum(cy, n - 1) * n + np.minimum(cx, n - 1), minlength=n * n).reshape(n, n) / (m * m)
    for _ in range(2):
        I = (I + sum(np.roll(I, s, e) for s in (1, -1) for e in (0, 1))) / 5
    png(D / 'T_Causticas.png', I / 6)      # 1 = seis veces la luz media
    N, raja = grietas()
    png(D / 'T_GrietasNormal.png', N)
    png(D / 'T_Manchas.png', manchas())
    png(D / 'T_Raja.png', raja)
    return sorted(f.name for f in D.glob('T_*.png'))


if __name__ == '__main__':
    from comun import Juego
    print('\n'.join(hacer(sys.argv[1] if len(sys.argv) > 1 else Juego().dir_importar / 'Texturas')))

"""Antes de subir algo a GitHub: busca datos privados, claves y archivos que no se pueden redistribuir.
  python revisar.py [carpeta]
En «.privado» (una palabra por línea, ignorado por git) se anotan nombres de clientes, proyectos u otros datos propios que tampoco tienen que salir.
"""
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
R = Path(sys.argv[1] if len(sys.argv) > 1 else '.').resolve()
g = subprocess.run(['git', '-C', str(R), 'ls-files', '-co', '--exclude-standard'], capture_output=True, text=True, encoding='utf-8')
F = [R / l for l in g.stdout.splitlines()] if g.returncode == 0 else [f for f in R.rglob('*') if f.is_file() and '.git' not in f.parts]
BUSCA = {'ruta de una persona': r'[A-Za-z]:[\\/]+Users[\\/]+(?!<|%|TU_|usuario)[\w.-]+', 'correo': r'\b[\w.+-]+@(?!example|anthropic)[\w-]{2,}\.(?:com|net|org|edu|gob|gov|io|dev|app|co|me|info|ni|ar|es|mx)\b',
         'clave o token': r'(ghp_|github_pat_|sk-[A-Za-z0-9]|AKIA|xox[bap]-|-----BEGIN [A-Z ]*PRIVATE)[\w-]*', 'enlace firmado': r'https?://\S+(Signature=|X-Amz-|token=)\S+'}
# Megascans, Fab, Sketchfab, Tripo: se pueden usar dentro del juego, no repartir sueltos.
NO_VA = {'.uasset', '.umap', '.fbx', '.glb', '.gltf', '.obj', '.blend', '.zip', '.7z', '.wav', '.mp3', '.exr', '.jpg', '.jpeg', '.tga', '.npz'}
P = R / '.privado'
mias = [l.strip() for l in P.read_text('utf-8').splitlines() if l.strip()] if P.exists() else []
n = 0
for f in F:
    q = f.relative_to(R).as_posix()
    if f == P:
        print('NO SUBIR', q)
        n += 1
        continue
    if f.suffix.lower() in NO_VA:
        print('REVISAR LICENCIA', q, '%.1f MB' % (f.stat().st_size / 1e6))
        n += 1
        continue
    try:
        t = f.read_text('utf-8')
    except (UnicodeDecodeError, OSError):
        print('BINARIO', q)
        n += 1
        continue
    for i, l in enumerate(t.splitlines(), 1):
        for k, e in BUSCA.items():
            for m in re.finditer(e, l):
                if f.name != 'revisar.py':
                    print('%s: %s:%d  %s' % (k.upper(), q, i, m.group(0)[:60]))
                    n += 1
        for w in mias:
            if re.search(r'\b%s\b' % re.escape(w), l, re.I):
                print('DATO PROPIO: %s:%d' % (q, i))
                n += 1
print('%d archivos, %s' % (len(F), 'limpio' if not n else '%d cosas para mirar' % n))
sys.exit(1 if n else 0)

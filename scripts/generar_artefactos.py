"""Genera los artefactos de ejemplo (tokens, AST, tabla de símbolos, IR, IR
optimizada y código objetivo) en examples/artefactos/<programa>/.

    python scripts/generar_artefactos.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROGRAMS = ['factorial', 'fibonacci', 'maximo']


def main() -> int:
    for name in PROGRAMS:
        out = ROOT / 'examples' / 'artefactos' / name
        p = subprocess.run([sys.executable, str(ROOT / 'compilar.py'), f'examples/{name}.mini', '-o', str(out)],
                           cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        if p.returncode != 0:
            print(p.stderr)
            return p.returncode
        (out / 'salida.txt').write_text(p.stdout.split('\n', 1)[1], encoding='utf-8')
        print(f'{name}: {", ".join(sorted(f.name for f in out.iterdir()))}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

"""Punto de entrada único del compilador.

    python compilar.py examples/factorial.mini            # compila y ejecuta
    python compilar.py examples/factorial.mini --all      # muestra todas las fases
    python compilar.py --help
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

from minilang.__main__ import main  # noqa: E402

if __name__ == '__main__':
    sys.exit(main())

"""Ponto de entrada do Piano Virtual Interativo.

Execute no terminal ou no VS Code com:
    python main.py
"""

import os
import sys

# Em executáveis Windows sem console (--windowed), sys.stdout e sys.stderr são None.
# Redireciona para os.devnull antes de importar bibliotecas que escrevem avisos (ex.: music21/pygame).
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from src.app import executar_app


def main() -> None:
    executar_app()


if __name__ == "__main__":
    main()

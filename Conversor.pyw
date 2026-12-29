# Lanzador de Conversor de formatos: funciona desde cualquier carpeta y sin ventana de consola.
import os
import sys

carpeta = os.path.dirname(os.path.abspath(__file__))
if carpeta not in sys.path:
    sys.path.insert(0, carpeta)

import conversor  # noqa: E402

conversor.main()

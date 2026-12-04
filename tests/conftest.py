"""Configuración común de los tests de secador-vs-toalla.

Define las rutas del repo y las referencias del reel original contra
las que se calibra la simulación.
"""
import os

#: Raíz del repositorio (el directorio padre de ``tests/``).
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#: Directorio con las series temporales medidas.
SERIES = os.path.join(RAIZ, "openfoam", "series")
#: Vídeo final renderizado.
VIDEO = os.path.join(RAIZ, "render", "secador-vs-toalla-9x16.mp4")

# Referencias del reel original (AeroJAX CFD, ver docs/modelo.md):
#: Pico de aerosol del secador en la zona de respiración (gotas/L).
REF_PICO_SECADOR = 19500.0
#: Pico de aerosol de la toalla (gotas/L; el reel muestra 850-900).
REF_PICO_TOALLA = 875.0
#: Aerosol al final del ciclo (14 s) del secador (gotas/L).
REF_FINAL_SECADOR = 16500.0
#: Aerosol al final del ciclo (14 s) de la toalla (gotas/L).
REF_FINAL_TOALLA = 440.0
#: Cociente final secador/toalla del reel (~37×; el pie dice 35×).
REF_COCIENTE_FINAL = 37.0

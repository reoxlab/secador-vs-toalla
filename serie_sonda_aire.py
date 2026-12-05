#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Serie de la sonda del penacho solo con gotas en el aire (v0.6.0).

La sonda empieza en z = 0,90 m, la cara superior de las manos. Las
gotas que caen sobre las manos se quedan pegadas a esa superficie
(z = 0,900 m exacto) y la sonda las cuenta, aunque no sean aerosol
en el aire. En la toalla son el 95-100 % del conteo (ver
verificar_sonda_toalla.py). Este script recalcula la serie de la
sonda desde los VTK completos (sin la submuestra del NPZ) separando
las gotas en el aire (z > 0,905 m) de las pegadas a las manos
(z <= 0,905 m), y escribe ``series/sonda_aire_<caso>.csv``.

Uso:
    python3 serie_sonda_aire.py
Escribe un CSV por caso y el pico y el final en el aire por consola.
"""

import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "openfoam"))

import postprocesar

#: Margen sobre la cara superior de las manos (z = 0,90 m): por encima
#: de 0,905 m la gota está en el aire, no reposando sobre la superficie.
Z_AIRE_M = 0.905


def serie_sonda_aire(raiz, nombre):
    """Calcula la serie de la sonda en el aire para un caso.

    Parámetros:
        raiz: directorio que contiene ``openfoam/``.
        nombre: ``"secador"`` o ``"toalla"``.

    Devuelve:
        Tupla ``(pico, t_pico, final)`` de la concentración en el aire
        en gotas/L, y escribe ``series/sonda_aire_<nombre>.csv``.
    """
    directorio_caso = os.path.join(raiz, "openfoam", nombre)
    patron = os.path.join(
        directorio_caso, "VTK", "lagrangian", "cloud", "cloud_*.vtk"
    )
    archivos = sorted(glob.glob(patron))
    if not archivos:
        raise RuntimeError("sin archivos VTK de nube en %s" % directorio_caso)
    tiempos_por_archivo = postprocesar.tiempos_de_nube(directorio_caso)
    archivos.sort(
        key=lambda ruta: tiempos_por_archivo[os.path.basename(ruta)]
    )
    filas = []
    for ruta_vtk in archivos:
        tiempo = tiempos_por_archivo[os.path.basename(ruta_vtk)]
        puntos, n_particula = postprocesar.leer_vtk_nube(ruta_vtk)
        (x0, x1), (y0, y1), (z0, z1) = postprocesar.SONDA_PENACHO
        dentro = (
            (puntos[:, 0] >= x0) & (puntos[:, 0] <= x1)
            & (puntos[:, 1] >= y0) & (puntos[:, 1] <= y1)
            & (puntos[:, 2] >= z0) & (puntos[:, 2] <= z1)
        )
        en_aire = dentro & (puntos[:, 2] > Z_AIRE_M)
        gotas = float(n_particula[en_aire].sum()) if en_aire.any() else 0.0
        filas.append(
            (
                tiempo,
                int(en_aire.sum()),
                gotas,
                gotas / postprocesar.VOLUMEN_SONDA_LITROS,
            )
        )
    filas.sort(key=lambda fila: fila[0])
    directorio_series = os.path.join(raiz, "openfoam", "series")
    ruta_csv = os.path.join(directorio_series, "sonda_aire_%s.csv" % nombre)
    with open(ruta_csv, "w", encoding="utf-8") as f:
        f.write("t_s,parcelas_sonda_aire,gotas_sonda_aire,concentracion_gotas_L\n")
        for tiempo, parcelas, gotas, concentracion in filas:
            f.write("%.6f,%d,%.1f,%.3f\n" % (tiempo, parcelas, gotas, concentracion))
    concentraciones = np.array([fila[3] for fila in filas])
    indice_pico = int(np.argmax(concentraciones))
    print(
        "%s aire: %d instantes, pico %.1f gotas/L a %.2f s, final %.1f gotas/L"
        % (
            nombre,
            len(filas),
            concentraciones[indice_pico],
            filas[indice_pico][0],
            concentraciones[-1],
        )
    )
    return (
        float(concentraciones[indice_pico]),
        float(filas[indice_pico][0]),
        float(concentraciones[-1]),
    )


def main(argv):
    """Punto de entrada del script.

    Parámetros:
        argv: argumentos; el primero opcional es la raíz del repo.

    Devuelve:
        0 si se escribieron las dos series en el aire.
    """
    raiz = argv[1] if len(argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    for nombre in ("secador", "toalla"):
        serie_sonda_aire(raiz, nombre)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

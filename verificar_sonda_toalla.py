#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verifica si las gotas de la toalla en la sonda están en el aire o
reposando sobre las manos (v0.6.0).

La sonda del penacho empieza en z = 0,90 m, justo la cara superior de
las manos (bloque sólido z 0,80-0,90 m). Si las gotas de la toalla se
acumulan sobre esa superficie, la sonda las cuenta aunque no sean
aerosol en el aire. Este script separa, en el instante final y en el
del pico de la sonda, las parcelas de la sonda que están pegadas a la
superficie (z <= 0,905 m) de las que están en el aire (z > 0,905 m),
y las compara con el secador.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "openfoam"))

import postprocesar

RAIZ = os.path.dirname(os.path.abspath(__file__))


def analizar(nombre):
    """Analiza la sonda de un caso en su instante final y en su pico.

    Parámetros:
        nombre: ``"secador"`` o ``"toalla"``.

    Devuelve:
        None; imprime el desglose por consola.
    """
    datos = np.load(
        os.path.join(RAIZ, "openfoam", "series", "posiciones_%s.npz" % nombre)
    )
    tiempos = datos["tiempos"]
    serie = np.genfromtxt(
        os.path.join(RAIZ, "openfoam", "series", "sonda_%s.csv" % nombre),
        delimiter=",",
        names=True,
    )
    indice_pico = int(np.argmax(serie["concentracion_gotas_L"]))
    for etiqueta, indice in (("pico", indice_pico), ("final", len(tiempos) - 1)):
        puntos = datos["p%d" % indice]
        n_particula = datos["n%d" % indice]
        (x0, x1), (y0, y1), (z0, z1) = postprocesar.SONDA_PENACHO
        dentro = (
            (puntos[:, 0] >= x0) & (puntos[:, 0] <= x1)
            & (puntos[:, 1] >= y0) & (puntos[:, 1] <= y1)
            & (puntos[:, 2] >= z0) & (puntos[:, 2] <= z1)
        )
        puntos_s = puntos[dentro]
        n_s = n_particula[dentro]
        # Pegadas a la superficie: z <= 0,905 m (5 mm sobre las manos).
        pegadas = puntos_s[:, 2] <= 0.905
        gotas_totales = float(n_s.sum()) if len(n_s) else 0.0
        gotas_pegadas = float(n_s[pegadas].sum()) if pegadas.any() else 0.0
        gotas_aire = gotas_totales - gotas_pegadas
        print(
            "%s %s t=%.2f s: sonda %d parcelas, %.0f gotas "
            "(%.0f pegadas a las manos, %.0f en el aire); "
            "z media en sonda %.3f m; z mín %.3f m"
            % (
                nombre,
                etiqueta,
                tiempos[indice],
                int(dentro.sum()),
                gotas_totales,
                gotas_pegadas,
                gotas_aire,
                float(puntos_s[:, 2].mean()) if len(puntos_s) else 0.0,
                float(puntos_s[:, 2].min()) if len(puntos_s) else 0.0,
            )
        )
        if len(puntos_s):
            print(
                "  concentración en sonda: %.1f gotas/L; "
                "solo aire (z > 0,905 m): %.1f gotas/L"
                % (
                    gotas_totales / postprocesar.VOLUMEN_SONDA_LITROS,
                    gotas_aire / postprocesar.VOLUMEN_SONDA_LITROS,
                )
            )


if __name__ == "__main__":
    for caso in ("secador", "toalla"):
        analizar(caso)

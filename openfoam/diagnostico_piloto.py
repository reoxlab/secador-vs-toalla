#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Diagnóstico de un piloto de ángulo del chorro (secador-vs-toalla v0.4.0).

Mide, en el último instante escrito de un caso piloto (2 s simulados),
el gas y las gotas en la zona de respiración:

- Gas: media de |U|, de U_z y de U_x, y máximo de |U|, sobre las celdas
  cuyo centro cae en la zona (leído del VTK del campo interno que
  escribe ``foamToVTK``).
- Gotas: concentración en gotas/L en la zona (reutiliza
  ``postprocesar.leer_vtk_nube`` y ``concentracion_en_zona``).

Uso:
    python3 diagnostico_piloto.py <directorio_del_caso> [angulo_grados]
Imprime un JSON con una línea por caso en la salida estándar.

El instante de cada archivo VTK interno se lee de ``log.foamToVTK``
(cada bloque ``Time: <t>`` va seguido de su línea ``Internal:``),
igual que ``postprocesar.tiempos_de_nube`` hace con las nubes.
"""

import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import postprocesar

#: Límites de la caja de la zona de respiración (m), como en postprocesar.
ZONA_RESPIRACION = postprocesar.ZONA_RESPIRACION


def tiempos_internos(directorio_caso):
    """Lee el instante de cada archivo VTK del campo interno.

    Parámetros:
        directorio_caso: ruta del caso OpenFOAM.

    Devuelve:
        Diccionario ``{tiempo_en_s: ruta_del_archivo_vtk}`` obtenido de
        ``log.foamToVTK``: cada bloque ``Time: <t>`` va seguido de la
        línea ``Internal: ".../VTK/secador_<paso>.vtk"`` de ese instante.
    """
    ruta_log = os.path.join(directorio_caso, "log.foamToVTK")
    tiempos = {}
    tiempo_actual = None
    with open(ruta_log, encoding="utf-8", errors="ignore") as f:
        for linea in f:
            linea = linea.strip()
            if linea.startswith("Time:"):
                try:
                    tiempo_actual = float(linea.split(":", 1)[1].strip())
                except ValueError:
                    tiempo_actual = None
            elif linea.startswith("Internal") and tiempo_actual is not None:
                coincidencia = re.search(r'"([^"]+\.vtk)"', linea)
                if coincidencia:
                    tiempos[tiempo_actual] = coincidencia.group(1)
    return tiempos


def leer_vtk_interno(ruta_vtk):
    """Lee el campo interno de velocidad de un VTK ASCII de foamToVTK.

    Parámetros:
        ruta_vtk: ruta del archivo ``secador_<paso>.vtk``.

    Devuelve:
        Tupla ``(centros, velocidades)``: ``centros`` es un array (N, 3)
        con el centro de cada celda en metros y ``velocidades`` un array
        (N, 3) con el vector U.air de cada celda en m/s. La malla es de
        hexaedros (blockMesh), así que el centro es la media de sus
        8 vértices.
    """
    with open(ruta_vtk, "r", encoding="utf-8", errors="ignore") as f:
        lineas = f.read().splitlines()
    puntos = None
    celdas = None
    velocidades = None
    i = 0
    while i < len(lineas):
        linea = lineas[i].strip()
        if linea.startswith("POINTS") and puntos is None:
            n_puntos = int(linea.split()[1])
            valores = []
            i += 1
            while len(valores) < 3 * n_puntos and i < len(lineas):
                valores.extend(
                    float(v)
                    for v in lineas[i].split()
                    if postprocesar._es_numero(v)
                )
                i += 1
            puntos = np.array(valores[: 3 * n_puntos], dtype=np.float64)
            puntos = puntos.reshape((n_puntos, 3))
            continue
        if linea.startswith("CELLS") and celdas is None:
            n_celdas = int(linea.split()[1])
            valores = []
            i += 1
            while len(valores) < 9 * n_celdas and i < len(lineas):
                valores.extend(
                    int(v)
                    for v in lineas[i].split()
                    if postprocesar._es_numero(v)
                )
                i += 1
            celdas = np.array(valores[: 9 * n_celdas], dtype=np.int64)
            celdas = celdas.reshape((n_celdas, 9))
            continue
        if linea.startswith("U.air") and velocidades is None:
            partes = linea.split()
            n_celdas = int(partes[2])
            valores = []
            i += 1
            while len(valores) < 3 * n_celdas and i < len(lineas):
                valores.extend(
                    float(v)
                    for v in lineas[i].split()
                    if postprocesar._es_numero(v)
                )
                i += 1
            velocidades = np.array(valores[: 3 * n_celdas], dtype=np.float64)
            velocidades = velocidades.reshape((n_celdas, 3))
            continue
        i += 1
    if puntos is None or celdas is None or velocidades is None:
        raise ValueError("sin campo interno completo en %s" % ruta_vtk)
    # Cada celda es un hexaedro: 8 vértices tras el contador.
    indices = celdas[:, 1:9]
    centros = puntos[indices].mean(axis=1)
    return centros, velocidades


def estadisticas_gas_en_zona(centros, velocidades):
    """Calcula las estadísticas del gas en la zona de respiración.

    Parámetros:
        centros: array (N, 3) con el centro de cada celda en metros.
        velocidades: array (N, 3) con el vector U.air de cada celda.

    Devuelve:
        Diccionario con el número de celdas en la zona, la media y el
        máximo de |U| (m/s) y las medias de U_z y U_x (m/s).
    """
    (x0, x1), (y0, y1), (z0, z1) = ZONA_RESPIRACION
    dentro = (
        (centros[:, 0] >= x0)
        & (centros[:, 0] <= x1)
        & (centros[:, 1] >= y0)
        & (centros[:, 1] <= y1)
        & (centros[:, 2] >= z0)
        & (centros[:, 2] <= z1)
    )
    vel = velocidades[dentro]
    modulos = np.linalg.norm(vel, axis=1)
    return {
        "celdas_zona": int(dentro.sum()),
        "U_media_m_s": float(modulos.mean()),
        "U_max_m_s": float(modulos.max()),
        "Uz_media_m_s": float(vel[:, 2].mean()),
        "Ux_media_m_s": float(vel[:, 0].mean()),
    }


def diagnosticar(directorio_caso, angulo_grados=None):
    """Diagnostica el último instante escrito de un caso piloto.

    Parámetros:
        directorio_caso: ruta del caso OpenFOAM (con VTK ya generado o
            por generar con foamToVTK).
        angulo_grados: ángulo del chorro bajo la horizontal, si se conoce
            (se anota en el resultado para comparar pilotos).

    Devuelve:
        Diccionario con el instante, las estadísticas del gas en la
        zona y la concentración de gotas en la zona.
    """
    postprocesar.convertir_a_vtk(directorio_caso)
    tiempos = tiempos_internos(directorio_caso)
    if not tiempos:
        raise RuntimeError("sin tiempos internos en %s" % directorio_caso)
    tiempo = max(tiempos)
    centros, velocidades = leer_vtk_interno(tiempos[tiempo])
    gas = estadisticas_gas_en_zona(centros, velocidades)
    tiempos_nube = postprocesar.tiempos_de_nube(directorio_caso)
    ruta_nube = None
    for archivo, tiempo_nube in tiempos_nube.items():
        if abs(tiempo_nube - tiempo) < 1e-6:
            ruta_nube = os.path.join(
                directorio_caso, "VTK", "lagrangian", "cloud", archivo
            )
            break
    if ruta_nube is None:
        raise RuntimeError("sin nube para t=%.3f s" % tiempo)
    puntos, n_particula = postprocesar.leer_vtk_nube(ruta_nube)
    parcelas, gotas, concentracion = postprocesar.concentracion_en_zona(
        puntos, n_particula
    )
    resultado = {"caso": os.path.basename(directorio_caso), "t_s": tiempo}
    if angulo_grados is not None:
        resultado["angulo_grados"] = float(angulo_grados)
    resultado.update(gas)
    resultado["parcelas_zona"] = parcelas
    resultado["gotas_zona"] = gotas
    resultado["concentracion_gotas_L"] = concentracion
    return resultado


def main(argv):
    """Punto de entrada del script.

    Parámetros:
        argv: argumentos; el primero es el directorio del caso y el
            segundo, opcional, el ángulo del chorro en grados.

    Devuelve:
        0 si el diagnóstico se imprimió como JSON en una línea.
    """
    if len(argv) < 2:
        print(
            "uso: diagnostico_piloto.py <directorio_del_caso> [angulo]",
            file=sys.stderr,
        )
        return 2
    angulo = float(argv[2]) if len(argv) > 2 else None
    resultado = diagnosticar(argv[1], angulo)
    print(json.dumps(resultado, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

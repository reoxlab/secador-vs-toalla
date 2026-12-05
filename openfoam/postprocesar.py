#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Posproceso de los casos secador-vs-toalla (v0.6.0).

Lee las posiciones lagrangianas de cada tiempo escrito (vía
``foamToVTK -ascii``), cuenta las gotas dentro de la zona de
respiración y dentro de la sonda del penacho, y escribe las series
temporales de concentración (gotas por litro) en ``series/``.

Zona de respiración (caja donde respira la persona frente al aparato):
x 0,5-1,3 m, y 0,55-1,05 m, z 1,4-1,8 m. Volumen: 0,16 m³ = 160 L.
Sonda del penacho (v0.6.0, ver docs/modelo.md §15.6): caja de
25,2 L entre la boca del secador y las manos, x 0,05-0,35 m,
y 0,65-0,95 m, z 0,90-1,18 m, atravesada en diagonal por el eje del
chorro. La concentración es la suma de ``nParticle`` de las parcelas
dentro de cada caja dividida por su volumen en litros.

Uso:
    python3 postprocesar.py [directorio_raiz]
El directorio raíz es el que contiene ``secador/`` y ``toalla/``.
"""

import glob
import json
import os
import re
import subprocess
import sys

import numpy as np

# ---------------------------------------------------------------------------
# Zona de respiración (metros). Volumen = 160 L.
# ---------------------------------------------------------------------------

#: Límites de la caja de la zona de respiración en x, y, z (m).
ZONA_RESPIRACION = ((0.5, 1.3), (0.55, 1.05), (1.4, 1.8))
#: Volumen de la zona de respiración en litros.
VOLUMEN_ZONA_LITROS = 160.0
#: Límites de la caja de la sonda del penacho en x, y, z (m).
#: Caja de 0,30 x 0,30 x 0,28 m = 25,2 L, toda en aire libre: por
#: encima de las manos (z >= 0,90 m, su cara superior), en la banda
#: en y del aparato (0,65-0,95 m) y pegada a la pared del chorro
#: (x >= 0,05 m, sin tocar el parche). El eje del chorro sale del
#: centro de la boca (x = 0, z = 1,16 m) a 40° bajo la horizontal y
#: cruza la caja en diagonal: entra por x = 0,05 m a z = 1,118 m y
#: sale por el fondo (z = 0,90 m) en x = 0,31 m. Ver §15.6.
SONDA_PENACHO = ((0.05, 0.35), (0.65, 0.95), (0.90, 1.18))
#: Volumen de la sonda del penacho en litros.
VOLUMEN_SONDA_LITROS = 25.2
#: Máximo de puntos guardados por instante para el renderizado.
MAX_PUNTOS_RENDER = 6000


def volumen_zona_litros():
    """Calcula el volumen de la zona de respiración en litros.

    Devuelve:
        Volumen en litros (0,16 m³ = 160 L).
    """
    (x0, x1), (y0, y1), (z0, z1) = ZONA_RESPIRACION
    return (x1 - x0) * (y1 - y0) * (z1 - z0) * 1000.0


def volumen_sonda_litros():
    """Calcula el volumen de la sonda del penacho en litros.

    Devuelve:
        Volumen en litros (0,0252 m³ = 25,2 L).
    """
    (x0, x1), (y0, y1), (z0, z1) = SONDA_PENACHO
    return (x1 - x0) * (y1 - y0) * (z1 - z0) * 1000.0


def es_directorio_tiempo(nombre):
    """Dice si un nombre de directorio es un instante de la simulación.

    Parámetros:
        nombre: nombre del directorio (por ejemplo ``"0.5"`` o ``"0"``).

    Devuelve:
        True si es un número (instante) distinto de cero.
    """
    try:
        return float(nombre) > 0.0
    except ValueError:
        return False


def convertir_a_vtk(directorio_caso):
    """Convierte todos los instantes escritos a VTK ASCII.

    Parámetros:
        directorio_caso: ruta del caso OpenFOAM (``secador`` o ``toalla``).

    Devuelve:
        Ruta del directorio ``VTK`` creado dentro del caso.
    """
    entorno = dict(os.environ)
    entorno["PATH"] = "/opt/openfoam14/bin:" + entorno.get("PATH", "")
    # foamToVTK necesita el entorno de OpenFOAM cargado.
    comando = (
        "source /opt/openfoam14/etc/bashrc && "
        "cd %s && nice -n 19 taskset -c 0-5 foamToVTK -ascii > log.foamToVTK 2>&1"
        % directorio_caso
    )
    subprocess.run(["bash", "-c", comando], check=True, env=entorno)
    return os.path.join(directorio_caso, "VTK")


def leer_vtk_nube(ruta_vtk):
    """Lee un archivo VTK ASCII de la nube lagrangiana.

    Parámetros:
        ruta_vtk: ruta del archivo ``cloud_*.vtk``.

    Devuelve:
        Tupla ``(puntos, n_particula)``: ``puntos`` es un array (N, 3)
        con las posiciones cartesianas en metros y ``n_particula`` un
        array (N,) con las gotas reales que representa cada parcela.
    """
    with open(ruta_vtk, "r", encoding="utf-8", errors="ignore") as f:
        lineas = f.read().splitlines()
    puntos = None
    n_particula = None
    i = 0
    while i < len(lineas):
        linea = lineas[i].strip()
        if linea.startswith("POINTS"):
            n_puntos = int(linea.split()[1])
            valores = []
            i += 1
            while len(valores) < 3 * n_puntos and i < len(lineas):
                valores.extend(
                    float(v) for v in lineas[i].split() if _es_numero(v)
                )
                i += 1
            puntos = np.array(valores[: 3 * n_puntos], dtype=np.float64)
            puntos = puntos.reshape((n_puntos, 3))
            continue
        if linea.startswith("nParticle"):
            partes = linea.split()
            n_tuplas = int(partes[2])
            valores = []
            i += 1
            while len(valores) < n_tuplas and i < len(lineas):
                valores.extend(
                    float(v) for v in lineas[i].split() if _es_numero(v)
                )
                i += 1
            n_particula = np.array(valores[:n_tuplas], dtype=np.float64)
            continue
        i += 1
    if puntos is None:
        raise ValueError("sin puntos en %s" % ruta_vtk)
    if n_particula is None:
        # Sin campo nParticle: cada parcela vale una gota.
        n_particula = np.ones(puntos.shape[0], dtype=np.float64)
    return puntos, n_particula


def _es_numero(texto):
    """Dice si un texto se puede leer como número flotante.

    Parámetros:
        texto: cadena a comprobar.

    Devuelve:
        True si ``float(texto)`` no lanza excepción.
    """
    try:
        float(texto)
        return True
    except ValueError:
        return False


def concentracion_en_caja(puntos, n_particula, caja, volumen_litros):
    """Calcula la concentración de gotas dentro de una caja.

    Parámetros:
        puntos: array (N, 3) con posiciones en metros.
        n_particula: array (N,) con las gotas por parcela.
        caja: tupla ``((x0, x1), (y0, y1), (z0, z1))`` con los límites
            de la caja en metros.
        volumen_litros: volumen de la caja en litros (el divisor de
            la concentración; debe ser el volumen de aire libre de la
            caja, no el geométrico si parte es sólida).

    Devuelve:
        Tupla ``(parcelas, gotas, concentracion)``: número de parcelas
        dentro de la caja, gotas totales dentro y concentración en
        gotas por litro.
    """
    (x0, x1), (y0, y1), (z0, z1) = caja
    dentro = (
        (puntos[:, 0] >= x0) & (puntos[:, 0] <= x1)
        & (puntos[:, 1] >= y0) & (puntos[:, 1] <= y1)
        & (puntos[:, 2] >= z0) & (puntos[:, 2] <= z1)
    )
    gotas = float(n_particula[dentro].sum()) if dentro.any() else 0.0
    return int(dentro.sum()), gotas, gotas / volumen_litros


def concentracion_en_zona(puntos, n_particula):
    """Calcula la concentración de gotas en la zona de respiración.

    Parámetros:
        puntos: array (N, 3) con posiciones en metros.
        n_particula: array (N,) con las gotas por parcela.

    Devuelve:
        Tupla ``(parcelas, gotas, concentracion)``: número de parcelas
        dentro de la caja, gotas totales dentro y concentración en
        gotas por litro.
    """
    return concentracion_en_caja(
        puntos, n_particula, ZONA_RESPIRACION, VOLUMEN_ZONA_LITROS
    )


def concentracion_en_sonda(puntos, n_particula):
    """Calcula la concentración de gotas en la sonda del penacho.

    Parámetros:
        puntos: array (N, 3) con posiciones en metros.
        n_particula: array (N,) con las gotas por parcela.

    Devuelve:
        Tupla ``(parcelas, gotas, concentracion)``: número de parcelas
        dentro de la sonda, gotas totales dentro y concentración en
        gotas por litro (volumen 25,2 L, todo aire libre).
    """
    return concentracion_en_caja(
        puntos, n_particula, SONDA_PENACHO, VOLUMEN_SONDA_LITROS
    )



def tiempos_de_nube(directorio_caso):
    """Lee el instante de cada archivo VTK de nube desde el log.

    Parámetros:
        directorio_caso: ruta del caso OpenFOAM (``secador`` o ``toalla``).

    Devuelve:
        Diccionario ``{nombre_de_archivo: tiempo_en_s}`` obtenido del
        ``log.foamToVTK``: cada bloque ``Time: <t>`` va seguido de la
        línea ``Lagrangian: ".../cloud_N.vtk"`` de ese instante.
        En OpenFOAM 14 foamToVTK escribe las nubes en plano
        (``VTK/lagrangian/cloud/``), sin subdirectorio por instante,
        así que el instante no se puede deducir de la ruta.
    """
    ruta_log = os.path.join(directorio_caso, 'log.foamToVTK')
    tiempos = {}
    tiempo_actual = None
    with open(ruta_log, encoding='utf-8', errors='ignore') as f:
        for linea in f:
            linea = linea.strip()
            if linea.startswith('Time:'):
                try:
                    tiempo_actual = float(linea.split(':', 1)[1].strip())
                except ValueError:
                    tiempo_actual = None
            elif 'Lagrangian:' in linea and tiempo_actual is not None:
                coincidencia = re.search(r'(cloud_\d+\.vtk)', linea)
                if coincidencia:
                    tiempos[coincidencia.group(1)] = tiempo_actual
    return tiempos


def procesar_caso(raiz, nombre):
    """Procesa un caso y escribe su serie temporal y sus posiciones.

    Parámetros:
        raiz: directorio que contiene el caso.
        nombre: ``"secador"`` o ``"toalla"``.

    Devuelve:
        Diccionario con el resumen del caso (pico, valor final y
        número de instantes procesados).
    """
    directorio_caso = os.path.join(raiz, nombre)
    directorio_vtk = convertir_a_vtk(directorio_caso)
    patron = os.path.join(directorio_vtk, "lagrangian", "cloud", "cloud_*.vtk")
    archivos = sorted(glob.glob(patron))
    if not archivos:
        raise RuntimeError("sin archivos VTK de nube en %s" % directorio_caso)

    tiempos = []
    filas = []
    filas_sonda = []
    nubes = {}
    rng = np.random.default_rng(20261204)
    tiempos_por_archivo = tiempos_de_nube(directorio_caso)
    # Los nombres cloud_<paso>.vtk no ordenan cronológicamente con glob
    # (p. ej. cloud_17972.vtk va antes que cloud_1798.vtk): se ordenan
    # por tiempo simulado para que el índice de p<i>/n<i> en el NPZ
    # coincida con tiempos[i], que es lo que espera el render.
    archivos.sort(
        key=lambda ruta: tiempos_por_archivo[os.path.basename(ruta)]
    )
    for indice, ruta_vtk in enumerate(archivos):
        # El instante se lee del log de foamToVTK (ver tiempos_de_nube).
        tiempo = tiempos_por_archivo[os.path.basename(ruta_vtk)]
        puntos, n_particula = leer_vtk_nube(ruta_vtk)
        parcelas, gotas, concentracion = concentracion_en_zona(
            puntos, n_particula
        )
        parcelas_s, gotas_s, concentracion_s = concentracion_en_sonda(
            puntos, n_particula
        )
        tiempos.append(tiempo)
        filas.append((tiempo, parcelas, gotas, concentracion))
        filas_sonda.append((tiempo, parcelas_s, gotas_s, concentracion_s))
        if puntos.shape[0] > MAX_PUNTOS_RENDER:
            elegidos = rng.choice(
                puntos.shape[0], MAX_PUNTOS_RENDER, replace=False
            )
            nubes["p%d" % indice] = puntos[elegidos].astype(np.float32)
            nubes["n%d" % indice] = n_particula[elegidos].astype(np.float32)
        else:
            nubes["p%d" % indice] = puntos.astype(np.float32)
            nubes["n%d" % indice] = n_particula.astype(np.float32)

    filas.sort(key=lambda fila: fila[0])
    filas_sonda.sort(key=lambda fila: fila[0])
    tiempos = np.array([fila[0] for fila in filas], dtype=np.float64)
    directorio_series = os.path.join(raiz, "series")
    os.makedirs(directorio_series, exist_ok=True)
    ruta_csv = os.path.join(directorio_series, "%s.csv" % nombre)
    with open(ruta_csv, "w", encoding="utf-8") as f:
        f.write("t_s,parcelas_zona,gotas_zona,concentracion_gotas_L\n")
        for tiempo, parcelas, gotas, concentracion in filas:
            f.write(
                "%.6f,%d,%.1f,%.3f\n"
                % (tiempo, parcelas, gotas, concentracion)
            )
    ruta_csv_sonda = os.path.join(
        directorio_series, "sonda_%s.csv" % nombre
    )
    with open(ruta_csv_sonda, "w", encoding="utf-8") as f:
        f.write("t_s,parcelas_sonda,gotas_sonda,concentracion_gotas_L\n")
        for tiempo, parcelas, gotas, concentracion in filas_sonda:
            f.write(
                "%.6f,%d,%.1f,%.3f\n"
                % (tiempo, parcelas, gotas, concentracion)
            )
    np.savez_compressed(
        os.path.join(directorio_series, "posiciones_%s.npz" % nombre),
        tiempos=tiempos,
        **nubes,
    )
    concentraciones = np.array([fila[3] for fila in filas])
    concentraciones_sonda = np.array([fila[3] for fila in filas_sonda])
    indice_pico = int(np.argmax(concentraciones))
    indice_pico_sonda = int(np.argmax(concentraciones_sonda))
    resumen = {
        "caso": nombre,
        "instantes": len(filas),
        "pico_gotas_L": float(concentraciones[indice_pico]),
        "t_pico_s": float(filas[indice_pico][0]),
        "final_gotas_L": float(concentraciones[-1]),
        "t_final_s": float(filas[-1][0]),
        "pico_sonda_gotas_L": float(
            concentraciones_sonda[indice_pico_sonda]
        ),
        "t_pico_sonda_s": float(filas_sonda[indice_pico_sonda][0]),
        "final_sonda_gotas_L": float(concentraciones_sonda[-1]),
    }
    print(
        "%s: %d instantes, pico %.1f gotas/L a %.2f s, final %.1f gotas/L; "
        "sonda pico %.1f gotas/L a %.2f s, final %.1f gotas/L"
        % (
            nombre,
            resumen["instantes"],
            resumen["pico_gotas_L"],
            resumen["t_pico_s"],
            resumen["final_gotas_L"],
            resumen["pico_sonda_gotas_L"],
            resumen["t_pico_sonda_s"],
            resumen["final_sonda_gotas_L"],
        )
    )
    return resumen


def main(argv):
    """Punto de entrada del script.

    Parámetros:
        argv: argumentos; el primero opcional es el directorio raíz.

    Devuelve:
        0 si ambos casos se procesaron y se escribió el resumen.
    """
    raiz = argv[1] if len(argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    resumenes = {}
    for nombre in ("secador", "toalla"):
        resumenes[nombre] = procesar_caso(raiz, nombre)
    secador = resumenes["secador"]
    toalla = resumenes["toalla"]
    cociente_final = (
        secador["final_gotas_L"] / toalla["final_gotas_L"]
        if toalla["final_gotas_L"] > 0
        else float("inf")
    )
    cociente_pico = (
        secador["pico_gotas_L"] / toalla["pico_gotas_L"]
        if toalla["pico_gotas_L"] > 0
        else float("inf")
    )
    resumen = {
        "secador": secador,
        "toalla": toalla,
        "cociente_final": cociente_final,
        "cociente_pico": cociente_pico,
        "volumen_zona_L": VOLUMEN_ZONA_LITROS,
        "volumen_sonda_L": VOLUMEN_SONDA_LITROS,
    }
    ruta_resumen = os.path.join(raiz, "series", "resumen.json")
    with open(ruta_resumen, "w", encoding="utf-8") as f:
        json.dump(resumen, f, indent=2, ensure_ascii=False)
    print(
        "cociente final secador/toalla: %.1f x; cociente de picos: %.1f x"
        % (cociente_final, cociente_pico)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

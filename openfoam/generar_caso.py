#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generador de los dos casos OpenFOAM del proyecto secador-vs-toalla (v0.5.0).

Genera, a partir de una plantilla común, los directorios de caso
``secador/`` (secador de chorro) y ``toalla/`` (toalla de papel) con el
solucionador ``denseParticleFoam`` (OpenFOAM 14, módulo
incompressibleDenseParticleFluid, nube MPPIC).

Geometría v0.3.0 (ver docs/modelo.md §11): un baño de 2,0 m (x) ×
1,6 m (y) × 2,4 m (z), malla base de 0,05 m con refinamiento local a
0,025 m en el penacho (banda central en y, 0,65-0,95 m, y tramos en z
0,90-1,80 m, incluida la boca), **100.152 celdas**, con las manos como
bloque sólido bajo la boca del aparato (x 0-0,35 m, y 0,65-0,95 m,
z 0,80-0,90 m, parche ``manos``). El dispositivo está en la pared
x = 0: parche ``chorro`` (0,30 m × 0,12 m, a 1,10 m de altura) y
rejilla ``salida`` en la pared opuesta. Gas con turbulencia k-omega
SST. El chorro del secador va a VELOCIDAD REAL (120 m/s en boquilla,
como un secador de manos de alta velocidad), inclinado
ANGULO_CHORRO_GRADOS bajo la horizontal y apuntando a las manos
(ver docs/modelo.md §13); en v0.3.0 iba a 34° y pasaba por encima
de ellas. La inyección de gotas
del secador se reparte entre el chorro (patchInjection) y la zona de
las manos (coneInjection con dispersión, gotas arrancadas de las
manos por el rebote del chorro); la toalla inyecta solo en la zona
de las manos. El total inyectado no cambia respecto a v0.2.0
(10⁶ gotas/s, ~0,65 mL por secado): no se inventa agua.

Uso:
    python3 generar_caso.py [directorio_raíz] [--salida {reducida,completa}]
Si no se da directorio, se usa el directorio del propio script.
La salida por defecto es la reducida (v0.5.0); ``completa`` genera
la salida de v0.4.0 (0,09 m²) como control para los pilotos.

Cambio v0.5.0 (ver docs/modelo.md §15): la rejilla ``salida`` se
reduce a un tercio (0,09 m² -> 0,03 m², solo la banda superior
z 2,30-2,40 m): las caras que dejan de ser salida pasan a ser pared
(rebote de gotas en vez de escape), para retener más gotas en el
baño y frenar la recirculación que barre la zona de respiración.
El chorro sigue a 120 m/s y 40°, y la malla sigue teniendo 100.152
celdas (el corte extra en z = 2,30 m parte un tramo en dos sin
cambiar el número total de celdas).
"""

import math
import os
import sys

# ---------------------------------------------------------------------------
# Parámetros de la geometría (metros, sistema métrico).
# ---------------------------------------------------------------------------

#: Longitud del baño en x (de la pared del aparato a la pared opuesta).
LX = 2.0
#: Profundidad del baño en y.
LY = 1.6
#: Altura del baño en z.
LZ = 2.4
#: Cortes en x: el tramo 0-0,35 m contiene las manos.
CORTES_X = [0.0, 0.35, 2.0]
#: Celdas por tramo en x (tamaño 0,05 m).
CELDAS_X = [7, 33]
#: Cortes en y: el tramo central (0,65-0,95 m) centra el aparato.
CORTES_Y = [0.0, 0.65, 0.95, 1.6]
#: Celdas por tramo en y: la banda central (penacho) va a 0,025 m,
#: los laterales a 0,05 m.
CELDAS_Y = [13, 12, 13]
#: Cortes en z: 0,80-0,90 m son las manos; 1,10-1,22 m la boca;
#: 1,22-1,80 m el penacho hasta la zona de respiración; 2,10-2,40 m
#: la rejilla de ventilación (v0.5.0: partida en 2,30 m para poder
#: reducir la salida a su tramo superior).
CORTES_Z = [0.0, 0.80, 0.90, 1.10, 1.22, 1.8, 2.1, 2.3, 2.4]
#: Celdas por tramo en z: 0,05 m fuera del penacho; 0,025 m en
#: 0,90-1,10 m y 1,22-1,80 m, y 0,024 m en la boca (1,10-1,22 m).
#: v0.5.0: el tramo 2,10-2,40 m se parte en 4 + 2 celdas de 0,05 m
#: (mismo total, 6): la malla no cambia (mismas caras de celda),
#: solo se añade una frontera interna de bloque en z = 2,30 m.
CELDAS_Z = [16, 2, 8, 5, 23, 6, 4, 2]
#: Tramo en x de las manos (índice en CORTES_X).
TRAMO_X_MANOS = 0
#: Tramo en y de las manos (índice en CORTES_Y).
TRAMO_Y_MANOS = 1
#: Tramo en z de las manos (índice en CORTES_Z).
TRAMO_Z_MANOS = 1
#: Tramo en y del aparato (índice en CORTES_Y).
TRAMO_Y_APARATO = 1
#: Tramo en z de la boca del aparato (índice en CORTES_Z).
TRAMO_Z_CHORRO = 3
#: Tramos en z de la rejilla de ventilación (índices en CORTES_Z).
#: v0.5.0: el tramo 2,10-2,40 m se parte en 2,10-2,30 m (tramo 6,
#: 4 celdas) y 2,30-2,40 m (tramo 7, 2 celdas). La salida COMPLETA
#: (v0.4.0) son los dos tramos (0,30 m × 0,30 m = 0,09 m²); la
#: salida REDUCIDA (v0.5.0) es solo el tramo superior (0,30 m ×
#: 0,10 m = 0,03 m², un tercio): las caras del tramo inferior pasan
#: a ser pared (rebote de gotas en vez de escape).
TRAMOS_Z_SALIDA_COMPLETA = (6, 7)
TRAMOS_Z_SALIDA_REDUCIDA = (7,)
#: Salida por defecto en v0.5.0: reducida (un tercio del área).
SALIDA_POR_DEFECTO = "reducida"


def area_salida_m2(reducida=True):
    """Devuelve el área de la rejilla de salida (m²).

    Parámetros:
        reducida: si es True (v0.5.0, por defecto), solo el tramo
            superior z 2,30-2,40 m (0,03 m²); si es False, la salida
            completa de v0.4.0, z 2,10-2,40 m (0,09 m²).

    Devuelve:
        Área en m²: ancho en y (0,30 m, banda del aparato) por alto
        en z (suma de los tramos de salida elegidos).
    """
    if reducida:
        tramos = TRAMOS_Z_SALIDA_REDUCIDA
    else:
        tramos = TRAMOS_Z_SALIDA_COMPLETA
    ancho_y = CORTES_Y[TRAMO_Y_APARATO + 1] - CORTES_Y[TRAMO_Y_APARATO]
    alto_z = sum(CORTES_Z[iz + 1] - CORTES_Z[iz] for iz in tramos)
    return ancho_y * alto_z
#: Caja de las manos como obstáculo sólido (m): x, y, z.
MANOS_CAJA = ((0.0, 0.35), (0.65, 0.95), (0.80, 0.90))
#: Punto de inyección cónica sobre las manos (m): justo encima de ellas.
POSICION_MANOS = (0.18, 0.80, 0.95)

# ---------------------------------------------------------------------------
# Ángulo del chorro del secador (v0.4.0).
# ---------------------------------------------------------------------------

#: Módulo de la velocidad del chorro del secador (m/s): velocidad real
#: en boquilla (los secadores de alta velocidad dan 100-200 m/s).
VELOCIDAD_CHORRO = 120.0
#: Ángulo del chorro del secador bajo la horizontal (grados, v0.4.0).
#: 40°: elegido por los pilotos de ángulo (ver docs/modelo.md §13):
#: el eje del chorro choca con la cara superior de las manos cerca de
#: su borde delantero (x = 0,31 m) y es el ángulo con más gotas en alto
#: (centro de masa z = 1,31 m a 2 s) y el único con U_z ascendente en
#: la zona (+0,45 m/s). Ángulos más empinados (55°/65°) hunden el
#: retorno por debajo de la zona; 34° (v0.3.0) no toca las manos.
ANGULO_CHORRO_GRADOS = 40.0


def vector_chorro(angulo_grados):
    """Devuelve el vector velocidad del chorro para un ángulo dado.

    Parámetros:
        angulo_grados: ángulo del chorro bajo la horizontal, en grados
            (0° es horizontal hacia +x, 90° es vertical hacia abajo).

    Devuelve:
        Tupla ``(ux, 0, uz)`` en m/s, con módulo VELOCIDAD_CHORRO.
    """
    radianes = math.radians(angulo_grados)
    return (
        VELOCIDAD_CHORRO * math.cos(radianes),
        0.0,
        -VELOCIDAD_CHORRO * math.sin(radianes),
    )


#: Vector velocidad del chorro del secador en v0.4.0.
VECTOR_CHORRO_V040 = vector_chorro(ANGULO_CHORRO_GRADOS)

# ---------------------------------------------------------------------------
# Parámetros de cada caso (AJUSTADOS, no medidos: ver docs/modelo.md).
# ---------------------------------------------------------------------------

CASOS = {
    "secador": {
        # Velocidad del chorro de aire (m/s): sale de la pared en +x y
        # hacia abajo (-z), como un secador de chorro real. El módulo
        # es 120 m/s: VELOCIDAD REAL en boquilla (los secadores de
        # alta velocidad dan 100-200 m/s; p. ej. Dyson Airblade
        # ~190 m/s). La dirección es ANGULO_CHORRO_GRADOS bajo la
        # horizontal (v0.4.0): el chorro apunta a las manos en vez de
        # pasar por encima de ellas, como en v0.3.0 (34°).
        "u_chorro": VECTOR_CHORRO_V040,
        # Velocidad inicial de las gotas inyectadas en el chorro (m/s).
        "u_inyeccion": VECTOR_CHORRO_V040,
        # Parcelas lagrangianas por segundo inyectadas en el chorro.
        "parcelas_por_segundo": 1000,
        # Gotas reales que representa cada parcela del chorro.
        "n_particula": 500,
        # Duración de la inyección = ciclo de secado (s).
        "duracion_inyeccion": 10.0,
        # Inyección cónica en la zona de las manos: gotas arrancadas de
        # las manos por el rebote del chorro, con dispersión en cono.
        # Dirección (hacia arriba y hacia fuera, +x) y módulo (m/s).
        "direccion_manos": (0.5, 0.0, 1.0),
        "umag_manos": 3.0,
        # Semiángulo del cono de dispersión (grados).
        "theta_manos": 35.0,
        # Parcelas por segundo y gotas por parcela en las manos.
        "pps_manos": 1000,
        "n_particula_manos": 500,
    },
    "toalla": {
        # Casi sin aire: solo una leve corriente (m/s) hacia abajo.
        "u_chorro": (0.2, 0.0, -0.2),
        # Sin inyección en el chorro: las gotas de la toalla salen de
        # las manos que se frotan, no de la boca del aparato.
        "u_inyeccion": None,
        "parcelas_por_segundo": 0,
        "n_particula": 50,
        "duracion_inyeccion": 10.0,
        # Inyección cónica en la zona de las manos: gotas que se
        # desprenden al frotar, con poca velocidad y mucha dispersión.
        "direccion_manos": (0.3, 0.0, 1.0),
        "umag_manos": 0.5,
        "theta_manos": 45.0,
        "pps_manos": 400,
        "n_particula_manos": 50,
    },
}

#: Tiempo físico simulado (s): ciclo de secado + 4 s de cola.
TIEMPO_FINAL = 14.0
#: Intervalo entre escrituras de resultados (s).
INTERVALO_ESCRITURA = 0.5
#: Paso de tiempo máximo permitido por el control adaptable (s).
DT_MAX = 0.005
#: Número de Courant máximo del control adaptable.
#: v0.3.0: 3,0 (validado por piloto, ver docs/modelo.md §11). Con el
#: chorro a 120 m/s y celdas de 0,025 m, Co 0,5 daría dt ~1e-4 s y
#: ~140.000 pasos (~16 h en HAL); Co 1,0 daría dt 1,8e-4 s y ~76.000
#: pasos (~7 h). PIMPLE es implícito y admite Co > 1; el piloto a
#: Co 3,0 (dt 5,6e-4 s) reproduce el campo de gas del piloto a Co 1,0
#: a 0,5 s dentro del 5 % (|U| en zona 6,68 vs 6,51 m/s; U_z -4,75 vs
#: -4,49 m/s) y las gotas se mueven menos de una celda por paso en el
#: penacho (30 m/s x 5,6e-4 s = 1,7 cm < 0,025 m) y ~1,3 celdas en el
#: chorro, que el seguimiento lagrangiano resuelve cara a cara.
MAX_CO = 3.0
#: Número de subdominios para la corrida en paralelo.
#: v0.3.0: 6 subdominios en los 6 núcleos físicos de HAL (0-5, sin
#: hiperhilos: HAL es un i5 de 6 núcleos con 12 hilos lógicos y MPI
#: solo ve 6 huecos en 0-7; con 8 rangos daba error de asignación).
#: El coordinador de ventilador-ventana ocupa los núcleos 8-11
#: (segundos hilos de los núcleos 2-5); nice 19 en la corrida.
N_SUBDOMINIOS = 6
#: Intensidad turbulenta supuesta en la boca (5 %) para k y omega.
INTENSIDAD_TURBULENTA = 0.05
#: Escala de longitud turbulenta en la boca (m): 7 % del diámetro
#: hidráulico de la boca (0,30 m × 0,12 m -> Dh = 0,171 m).
LONGITUD_TURBULENTA = 0.012


def _indice_vertice(ix, iy, iz):
    """Devuelve el índice de un vértice de la malla.

    Parámetros:
        ix: índice en x (0..2, según CORTES_X).
        iy: índice en y (0..3, según CORTES_Y).
        iz: índice en z (0..6, según CORTES_Z).

    Devuelve:
        Índice entero único del vértice en la lista de blockMeshDict.
    """
    return (iz * len(CORTES_Y) + iy) * len(CORTES_X) + ix


def _cabecera(objeto, clase, ubicacion):
    """Devuelve la cabecera FoamFile de un archivo OpenFOAM.

    Parámetros:
        objeto: nombre del objeto (p. ej. ``"blockMeshDict"``).
        clase: clase del archivo (p. ej. ``"dictionary"``).
        ubicacion: directorio del archivo (p. ej. ``"system"``).

    Devuelve:
        Texto de la cabecera con el formato estándar de OpenFOAM 14.
    """
    return """/*--------------------------------*- C++ -*----------------------------------*\\
  =========                 |
  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\\\    /   O peration     | Website:  https://openfoam.org
    \\\\  /    A nd           | Version:  14
     \\\\/     M anipulation  |
\\*---------------------------------------------------------------------------*/
FoamFile
{
    format      ascii;
    class       %s;
    location    "%s";
    object      %s;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //
""" % (clase, ubicacion, objeto)


def generar_block_mesh_dict(tramos_salida=TRAMOS_Z_SALIDA_REDUCIDA):
    """Genera el texto de blockMeshDict del baño (v0.3.0, salida v0.5.0).

    Construye 41 bloques (2 tramos en x × 3 en y × 8 en z, menos el
    bloque sólido de las manos) que cubren todo el baño, con los
    parches ``chorro`` (boca del aparato en x = 0), ``salida``
    (rejilla en x = 2,0 m), ``manos`` (caras del bloque sólido de las
    manos, con la normal hacia el fluido) y ``paredes`` (resto).
    La malla es conforme (blockMesh no admite refinamiento
    no conforme): el refinamiento a 0,025 m del penacho se hace con
    tramos completos — banda central en y y tramos en z 0,90-1,80 m
    — que se extienden por todo el baño en esa franja.
    La salida v0.5.0 (por defecto) es solo el tramo superior
    z 2,30-2,40 m (0,03 m²); con ``tramos_salida`` = (6, 7) se
    genera la salida completa de v0.4.0 (0,09 m²).

    Parámetros:
        tramos_salida: tupla con los índices en CORTES_Z de los
            tramos que forman la rejilla ``salida`` (por defecto,
            solo el tramo superior, salida reducida v0.5.0).

    Devuelve:
        Texto completo del archivo blockMeshDict (unidades en metros).
    """
    # Vértices: x en CORTES_X, y en CORTES_Y, z en CORTES_Z.
    lineas_vertices = []
    for iz, z in enumerate(CORTES_Z):
        for iy, y in enumerate(CORTES_Y):
            for ix, x in enumerate(CORTES_X):
                lineas_vertices.append("    (%.3f %.3f %.3f)" % (x, y, z))
    vertices = "\n".join(lineas_vertices)

    bloques = []
    caras_por_parche = {
        "paredes": [],
        "chorro": [],
        "salida": [],
        "manos": [],
    }
    for iz in range(len(CORTES_Z) - 1):
        for iy in range(len(CORTES_Y) - 1):
            for ix in range(len(CORTES_X) - 1):
                # El bloque de las manos es sólido: no se malla.
                if (
                    ix == TRAMO_X_MANOS
                    and iy == TRAMO_Y_MANOS
                    and iz == TRAMO_Z_MANOS
                ):
                    continue
                v0 = _indice_vertice(ix, iy, iz)
                v1 = _indice_vertice(ix + 1, iy, iz)
                v2 = _indice_vertice(ix + 1, iy + 1, iz)
                v3 = _indice_vertice(ix, iy + 1, iz)
                v4 = _indice_vertice(ix, iy, iz + 1)
                v5 = _indice_vertice(ix + 1, iy, iz + 1)
                v6 = _indice_vertice(ix + 1, iy + 1, iz + 1)
                v7 = _indice_vertice(ix, iy + 1, iz + 1)
                bloques.append(
                    "    hex (%d %d %d %d %d %d %d %d) (%d %d %d)"
                    " simpleGrading (1 1 1)"
                    % (
                        v0, v1, v2, v3, v4, v5, v6, v7,
                        CELDAS_X[ix], CELDAS_Y[iy], CELDAS_Z[iz],
                    )
                )
                # Caras de contorno del bloque, con la normal hacia fuera.
                # x = 0 (pared del aparato).
                if ix == 0:
                    cara = (v0, v4, v7, v3)
                    if iy == TRAMO_Y_APARATO and iz == TRAMO_Z_CHORRO:
                        caras_por_parche["chorro"].append(cara)
                    else:
                        caras_por_parche["paredes"].append(cara)
                # x = LX (pared opuesta).
                if ix == len(CORTES_X) - 2:
                    cara = (v1, v2, v6, v5)
                    if iy == TRAMO_Y_APARATO and iz in tramos_salida:
                        caras_por_parche["salida"].append(cara)
                    else:
                        caras_por_parche["paredes"].append(cara)
                # y = 0 y y = LY.
                if iy == 0:
                    caras_por_parche["paredes"].append((v0, v1, v5, v4))
                if iy == len(CORTES_Y) - 2:
                    caras_por_parche["paredes"].append((v3, v7, v6, v2))
                # z = 0 (suelo) y z = LZ (techo).
                if iz == 0:
                    caras_por_parche["paredes"].append((v0, v3, v2, v1))
                if iz == len(CORTES_Z) - 2:
                    caras_por_parche["paredes"].append((v4, v5, v6, v7))
                # Caras de las manos (bloque sólido): la cara del bloque
                # vecino que toca el sólido, con la normal hacia el
                # fluido (hacia fuera del sólido). La cara en x = 0 no
                # se añade: coincide con la pared del aparato.
                # Cara superior de las manos (z = 0,90 m, normal +z).
                if (
                    ix == TRAMO_X_MANOS
                    and iy == TRAMO_Y_MANOS
                    and iz == TRAMO_Z_MANOS + 1
                ):
                    caras_por_parche["manos"].append((v0, v1, v2, v3))
                # Cara inferior de las manos (z = 0,80 m, normal -z).
                if (
                    ix == TRAMO_X_MANOS
                    and iy == TRAMO_Y_MANOS
                    and iz == TRAMO_Z_MANOS - 1
                ):
                    caras_por_parche["manos"].append((v4, v7, v6, v5))
                # Cara exterior de las manos (x = 0,35 m, normal +x).
                if (
                    ix == TRAMO_X_MANOS + 1
                    and iy == TRAMO_Y_MANOS
                    and iz == TRAMO_Z_MANOS
                ):
                    caras_por_parche["manos"].append((v0, v3, v7, v4))
                # Cara lateral de las manos en y = 0,65 m (normal -y).
                if (
                    ix == TRAMO_X_MANOS
                    and iy == TRAMO_Y_MANOS - 1
                    and iz == TRAMO_Z_MANOS
                ):
                    caras_por_parche["manos"].append((v3, v2, v6, v7))
                # Cara lateral de las manos en y = 0,95 m (normal +y).
                if (
                    ix == TRAMO_X_MANOS
                    and iy == TRAMO_Y_MANOS + 1
                    and iz == TRAMO_Z_MANOS
                ):
                    caras_por_parche["manos"].append((v0, v4, v5, v1))

    def _texto_caras(caras):
        """Formatea una lista de caras como líneas de blockMeshDict."""
        return "\n".join(
            "            (%d %d %d %d)" % cara for cara in caras
        )

    return (
        _cabecera("blockMeshDict", "dictionary", "system")
        + """// Baño reducido: 2,0 m (x) x 1,6 m (y) x 2,4 m (z), malla base de
// 0,05 m con refinamiento local a 0,025 m en el penacho (banda central
// en y, tramos en z 0,90-1,80 m). Chorro a 120 m/s (v0.3.0).
// Manos como bloque sólido bajo la boca (x 0-0,35 m, y 0,65-0,95 m,
// z 0,80-0,90 m). Salida reducida a un tercio (v0.5.0): solo la banda
// superior z 2,30-2,40 m (0,03 m²); el resto de la rejilla es pared.
// Generado por generar_caso.py — no editar a mano.

vertices
(
%(vertices)s
);

blocks
(
%(bloques)s
);

edges
(
);

boundary
(
    paredes
    {
        type wall;
        faces
        (
%(caras_paredes)s
        );
    }

    chorro
    {
        type patch;
        faces
        (
%(caras_chorro)s
        );
    }

    salida
    {
        type patch;
        faces
        (
%(caras_salida)s
        );
    }

    manos
    {
        type wall;
        faces
        (
%(caras_manos)s
        );
    }
);

// ************************************************************************* //
"""
        % {
            "vertices": vertices,
            "bloques": "\n".join(bloques),
            "caras_paredes": _texto_caras(caras_por_parche["paredes"]),
            "caras_chorro": _texto_caras(caras_por_parche["chorro"]),
            "caras_salida": _texto_caras(caras_por_parche["salida"]),
            "caras_manos": _texto_caras(caras_por_parche["manos"]),
        }
    )


def generar_control_dict(tiempo_final=TIEMPO_FINAL):
    """Genera el texto de system/controlDict.

    Parámetros:
        tiempo_final: tiempo físico simulado en segundos (14 s en la
            corrida completa: 10 s de secado + 4 s de cola; 2 s en
            los pilotos de ángulo).

    Paso adaptable con Courant máximo 3,0 (v0.3.0, validado por
    piloto) y escritura cada 0,5 s.

    Devuelve:
        Texto completo del archivo controlDict.
    """
    return (
        _cabecera("controlDict", "dictionary", "system")
        + """
solver          incompressibleDenseParticleFluid;

startFrom       startTime;

startTime       0.0;

stopAt          endTime;

endTime         %(tfin).1f;

deltaT          0.001;

adjustTimeStep  yes;

maxCo           %(maxco).1f;

maxDeltaT       %(dtmax)g;

writeControl    runTime;

writeInterval   %(wint).1f;

purgeWrite      0;

writeFormat     ascii;

writePrecision  6;

writeCompression off;

timeFormat      general;

timePrecision   6;

runTimeModifiable yes;

// ************************************************************************* //
"""
        % {
            "tfin": tiempo_final,
            "maxco": MAX_CO,
            "dtmax": DT_MAX,
            "wint": INTERVALO_ESCRITURA,
        }
    )


def _k_omega_inicial(parametros):
    """Calcula k y omega iniciales en la boca a partir del chorro.

    Parámetros:
        parametros: diccionario del caso con ``u_chorro`` (m/s).

    Devuelve:
        Tupla ``(k, omega)``: energía cinética turbulenta (m²/s²) con
        intensidad turbulenta del 5 % y disipación específica (1/s)
        con escala de longitud de 0,012 m. Son valores AJUSTADOS, no
        medidos; solo fijan el nivel de turbulencia de entrada.
    """
    ux, uy, uz = parametros["u_chorro"]
    modulo = math.sqrt(ux * ux + uy * uy + uz * uz)
    k = 1.5 * (INTENSIDAD_TURBULENTA * modulo) ** 2
    k = max(k, 1e-6)
    omega = math.sqrt(k) / (0.55 * LONGITUD_TURBULENTA)
    return k, max(omega, 1.0)


def generar_u_air(parametros):
    """Genera el texto de 0/U.air (campo de velocidad del aire).

    Parámetros:
        parametros: diccionario del caso con ``u_chorro`` (m/s).

    Devuelve:
        Texto completo del archivo U.air.
    """
    ux, uy, uz = parametros["u_chorro"]
    return (
        _cabecera("U.air", "volVectorField", "0")
        + """
dimensions      [velocity];

internalField   uniform (0 0 0);

boundaryField
{
    paredes
    {
        type            noSlip;
    }

    manos
    {
        type            noSlip;
    }

    chorro
    {
        type            fixedValue;
        value           uniform (%(ux)g %(uy)g %(uz)g);
    }

    salida
    {
        type            inletOutlet;
        phi             phi.air;
        inletValue      uniform (0 0 0);
    }
}


// ************************************************************************* //
"""
        % {"ux": ux, "uy": uy, "uz": uz}
    )


def generar_p():
    """Genera el texto de 0/p (presión cinemática).

    Devuelve:
        Texto completo del archivo p.
    """
    return (
        _cabecera("p", "volScalarField", "0")
        + """
dimensions      [kinematicPressure];

internalField   uniform 0;

boundaryField
{
    paredes
    {
        type            fixedFluxPressure;
        value           $internalField;
    }

    manos
    {
        type            fixedFluxPressure;
        value           $internalField;
    }

    chorro
    {
        type            fixedFluxPressure;
        value           $internalField;
    }

    salida
    {
        type            fixedValue;
        value           uniform 0;
    }
}

// ************************************************************************* //
"""
    )


def generar_k_air(parametros):
    """Genera el texto de 0/k.air (energía cinética turbulenta).

    Parámetros:
        parametros: diccionario del caso con ``u_chorro`` (m/s).

    Devuelve:
        Texto completo del archivo k.air, con funciones de pared
        kqRWallFunction en paredes y manos.
    """
    k, _omega = _k_omega_inicial(parametros)
    return (
        _cabecera("k.air", "volScalarField", "0")
        + """
dimensions      [0 2 -2 0 0 0 0];

internalField   uniform %(k)g;

boundaryField
{
    paredes
    {
        type            kqRWallFunction;
        value           uniform %(k)g;
    }

    manos
    {
        type            kqRWallFunction;
        value           uniform %(k)g;
    }

    chorro
    {
        type            fixedValue;
        value           uniform %(k)g;
    }

    salida
    {
        type            inletOutlet;
        phi             phi.air;
        inletValue      uniform %(k)g;
        value           uniform %(k)g;
    }
}

// ************************************************************************* //
"""
        % {"k": k}
    )


def generar_omega_air(parametros):
    """Genera el texto de 0/omega.air (disipación específica).

    Parámetros:
        parametros: diccionario del caso con ``u_chorro`` (m/s).

    Devuelve:
        Texto completo del archivo omega.air, con funciones de pared
        omegaWallFunction en paredes y manos.
    """
    _k, omega = _k_omega_inicial(parametros)
    return (
        _cabecera("omega.air", "volScalarField", "0")
        + """
dimensions      [0 0 -1 0 0 0 0];

internalField   uniform %(omega)g;

boundaryField
{
    paredes
    {
        type            omegaWallFunction;
        value           uniform %(omega)g;
    }

    manos
    {
        type            omegaWallFunction;
        value           uniform %(omega)g;
    }

    chorro
    {
        type            fixedValue;
        value           uniform %(omega)g;
    }

    salida
    {
        type            inletOutlet;
        phi             phi.air;
        inletValue      uniform %(omega)g;
        value           uniform %(omega)g;
    }
}

// ************************************************************************* //
"""
        % {"omega": omega}
    )


def generar_nut_air():
    """Genera el texto de 0/nut.air (viscosidad turbulenta).

    Devuelve:
        Texto completo del archivo nut.air, con nutkWallFunction en
        paredes y manos. El valor inicial es cero: el modelo k-omega
        SST lo calcula a partir de k y omega en cada paso.
    """
    return (
        _cabecera("nut.air", "volScalarField", "0")
        + """
dimensions      [0 2 -1 0 0 0 0];

internalField   uniform 0;

boundaryField
{
    paredes
    {
        type            nutkWallFunction;
        value           uniform 0;
    }

    manos
    {
        type            nutkWallFunction;
        value           uniform 0;
    }

    chorro
    {
        type            calculated;
        value           uniform 0;
    }

    salida
    {
        type            calculated;
        value           uniform 0;
    }
}

// ************************************************************************* //
"""
    )


def _distribucion_tamanos():
    """Devuelve el texto de la distribución de tamaños de gota.

    Distribución normal de diámetros 10-100 µm, media 50 µm,
    σ 15 µm (aerosol respirable).

    Devuelve:
        Texto del subdiccionario ``sizeDistribution``.
    """
    return """sizeDistribution
            {
                type            normal;
                Q               0;
                min             10e-6;
                max             100e-6;
                mu              50e-6;
                sigma           15e-6;
            }"""


def generar_cloud_properties(parametros):
    """Genera el texto de constant/cloudProperties (nube MPPIC).

    Parámetros:
        parametros: diccionario del caso (inyección, tamaño de gota).

    Devuelve:
        Texto completo del archivo cloudProperties, con dispersión
        turbulenta estocástica (stochasticDispersionRAS, ligada al
        k-omega SST), inyección en el chorro (si el caso la tiene) e
        inyección cónica en la zona de las manos, y rebote en paredes
        y manos.
    """
    px, py, pz = POSICION_MANOS
    dx, dy, dz = parametros["direccion_manos"]
    if parametros["u_inyeccion"] is not None:
        ux, uy, uz = parametros["u_inyeccion"]
        inyeccion_chorro = """
        modelo1
        {
            type            patchInjection;
            patchName       chorro;
            U0              (%(ux)g %(uy)g %(uz)g);
            nParticle       %(npart)d;
            parcelsPerSecond %(pps)d;
            %(distrib)s
            SOI             0;
            duration        %(dur).1f;
        }
""" % {
            "ux": ux,
            "uy": uy,
            "uz": uz,
            "npart": parametros["n_particula"],
            "pps": parametros["parcelas_por_segundo"],
            "distrib": _distribucion_tamanos(),
            "dur": parametros["duracion_inyeccion"],
        }
        nombre_cono = "modelo2"
    else:
        inyeccion_chorro = ""
        nombre_cono = "modelo1"
    inyeccion_manos = """
        %(nombre)s
        {
            type            coneInjection;
            SOI             0;
            duration        %(dur).1f;
            position        (%(px)g %(py)g %(pz)g);
            direction       (%(dx)g %(dy)g %(dz)g);
            parcelBasisType fixed;
            nParticle       %(npart)d;
            parcelsPerSecond %(pps)d;
            uniformParcelSize nParticle;
            flowRateProfile constant 1;
            Umag            constant %(umag)g;
            thetaInner      constant 0;
            thetaOuter      constant %(theta)g;
            %(distrib)s
        }
""" % {
        "nombre": nombre_cono,
        "dur": parametros["duracion_inyeccion"],
        "px": px,
        "py": py,
        "pz": pz,
        "dx": dx,
        "dy": dy,
        "dz": dz,
        "npart": parametros["n_particula_manos"],
        "pps": parametros["pps_manos"],
        "umag": parametros["umag_manos"],
        "theta": parametros["theta_manos"],
        "distrib": _distribucion_tamanos(),
    }
    return (
        _cabecera("cloudProperties", "dictionary", "constant")
        + """// Nube MPPIC de gotas de agua (rho = 1000 kg/m3). Distribución de tamaños
// normal, media 50 micras (aerosol respirable), 10-100 micras.

type        MPPICCloud;

solution
{
    coupled         true;
    transient       yes;
    cellValueSourceCorrection on;

    interpolationSchemes
    {
        rho.air         cell;
        U.air           cellPoint;
        mu.air          cell;
        alpha.air       cell;
    }

    averagingMethod basic;

    integrationSchemes
    {
        U               Euler;
    }

    sourceTerms
    {
        schemes
        {
            U semiImplicit 1;
        }
    }
}

constantProperties
{
    rho0            1000;
}

subModels
{
    particleForces
    {
        WenYuDrag
        {
            alphac alpha.air;
        }

        gravity
        {
        }
    }

    injectionModels
    {
%(inyeccion_chorro)s%(inyeccion_manos)s    }

    dispersionModel stochasticDispersionRAS;

    patchInteractionModel localInteraction;

    localInteraction
    {
        patches
        (
            paredes
            {
                type rebound;
                e    0.2;
                mu   0.3;
            }

            manos
            {
                type rebound;
                e    0.2;
                mu   0.3;
            }

            "chorro|salida"
            {
                type escape;
            }
        );
    }

    heatTransferModel none;

    surfaceFilmModel none;

    packingModel none;

    dampingModel relaxation;

    relaxation
    {
        timeScaleModel
        {
            type nonEquilibrium;
            alphaPacked 0.58;
            e 0.9;
        }
    }

    isotropyModel stochastic;

    stochastic
    {
        timeScaleModel
        {
            type isotropic;
            alphaPacked 0.58;
            e 0.9;
        }
    }

    stochasticCollisionModel none;

    radiation off;
}


cloudFunctions
{
    volumeFraction1
    {
        type volumeFraction;
    }

    massFlux1
    {
        type massFlux;
    }
}


// ************************************************************************* //
"""
        % {
            "inyeccion_chorro": inyeccion_chorro,
            "inyeccion_manos": inyeccion_manos,
        }
    )


# Archivos fijos (idénticos en ambos casos), copiados del tutorial
# injectionChannel de OpenFOAM 14 y adaptados a este baño.
_FV_SCHEMES = (
    _cabecera("fvSchemes", "dictionary", "system")
    + """
ddtSchemes
{
    default         Euler;
}

gradSchemes
{
    default         Gauss linear;
}

divSchemes
{
    default         none;

    div(alphaPhi.air,U.air)    Gauss linearUpwindV unlimited;
    div(alphaPhi.air,k.air)    Gauss linearUpwind unlimited;
    div(alphaPhi.air,omega.air) Gauss linearUpwind unlimited;
    div(((alpha.air*nuEff.air)*dev2(T(grad(U.air))))) Gauss linear;
}

laplacianSchemes
{
    default         Gauss linear corrected;
}

interpolationSchemes
{
    default         linear;
}

snGradSchemes
{
    default         corrected;
}

wallDist
{
    method          meshWave;
}

// ************************************************************************* //
"""
)

_FV_SOLUTION = (
    _cabecera("fvSolution", "dictionary", "system")
    + """
solvers
{
    alpha.air
    {
        max             0.9;
    }

    p
    {
        solver          GAMG;
        tolerance       1e-06;
        relTol          0.01;
        smoother        GaussSeidel;
    }

    pFinal
    {
        solver          GAMG;
        tolerance       1e-06;
        relTol          0;
        smoother        GaussSeidel;
    }

    "(U|k|omega).*"
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-05;
        relTol          0.1;
    }

    "(U|k|omega).*Final"
    {
        $U;
        tolerance       1e-05;
        relTol          0;
    }
}

PIMPLE
{
    nOuterCorrectors 1;
    nCorrectors     2;
    momentumPredictor yes;
    nNonOrthogonalCorrectors 0;
    pRefCell        0;
    pRefValue       0;
}

// ************************************************************************* //
"""
)

_MOMENTUM_TRANSPORT = (
    _cabecera("momentumTransport.air", "dictionary", "constant")
    + """
// Turbulencia k-omega SST (v0.3.0): resuelve la mezcla del penacho
// que sube desde las manos hasta la zona de respiración.

simulationType  RAS;

RAS
{
    model               kOmegaSST;

    turbulence          on;

    printCoeffs         on;
}

// ************************************************************************* //
"""
)

_PHYSICAL_PROPERTIES = (
    _cabecera("physicalProperties", "dictionary", "constant")
    + """
continuousPhaseName air;

rho.air         1.2;

viscosityModel  constant;
nu              1.5e-05;

// ************************************************************************* //
"""
)

_G = (
    _cabecera("g", "uniformDimensionedVectorField", "constant")
    + """// Gravedad terrestre (el tutorial de referencia la pone a cero).

dimensions      [acceleration];
value           (0 0 -9.81);


// ************************************************************************* //
"""
)

_FUNCTIONS = (
    _cabecera("functions", "dictionary", "system")
    + """// Sin funciones de muestreo: el posproceso lee las posiciones
// lagrangianas (foamToVTK) y cuenta las gotas en la zona de respiración.

// ************************************************************************* //
"""
)


def generar_decompose_par():
    """Genera el texto de system/decomposeParDict.

    Descomposición scotch en 6 subdominios para correr en paralelo en
    HAL (núcleos 0-5, los 6 físicos; los núcleos 8-11 los ocupa el
    coordinador de ventilador-ventana, al que no se estorba).

    Devuelve:
        Texto completo del archivo decomposeParDict.
    """
    return (
        _cabecera("decomposeParDict", "dictionary", "system")
        + """
numberOfSubdomains %(nsub)d;

method          scotch;

// ************************************************************************* //
"""
        % {"nsub": N_SUBDOMINIOS}
    )


def escribir_caso(raiz, nombre, tiempo_final=TIEMPO_FINAL, angulo_grados=None,
                 salida=SALIDA_POR_DEFECTO):
    """Escribe el directorio de un caso OpenFOAM completo.

    Parámetros:
        raiz: directorio donde se crea la carpeta del caso.
        nombre: ``"secador"`` o ``"toalla"`` (clave de CASOS).
        tiempo_final: tiempo físico simulado en segundos (14 s en la
            corrida completa; 2 s en los pilotos de ángulo).
        angulo_grados: si se da (solo para el secador), el chorro va a
            ese ángulo bajo la horizontal en vez de a
            ANGULO_CHORRO_GRADOS (para los pilotos de ángulo).
        salida: ``"reducida"`` (v0.5.0, por defecto, 0,03 m²) o
            ``"completa"`` (v0.4.0, 0,09 m², control para pilotos).

    Devuelve:
        Ruta absoluta del directorio del caso creado.
    """
    parametros = dict(CASOS[nombre])
    if angulo_grados is not None and nombre == "secador":
        vector = vector_chorro(angulo_grados)
        parametros["u_chorro"] = vector
        parametros["u_inyeccion"] = vector
    if salida == "reducida":
        tramos_salida = TRAMOS_Z_SALIDA_REDUCIDA
    elif salida == "completa":
        tramos_salida = TRAMOS_Z_SALIDA_COMPLETA
    else:
        raise ValueError("salida debe ser 'reducida' o 'completa'")
    ruta = os.path.join(raiz, nombre)
    for sub in ("0", "constant", "system"):
        os.makedirs(os.path.join(ruta, sub), exist_ok=True)
    archivos = {
        "system/blockMeshDict": generar_block_mesh_dict(tramos_salida),
        "system/controlDict": generar_control_dict(tiempo_final),
        "system/fvSchemes": _FV_SCHEMES,
        "system/fvSolution": _FV_SOLUTION,
        "system/functions": _FUNCTIONS,
        "system/decomposeParDict": generar_decompose_par(),
        "constant/momentumTransport.air": _MOMENTUM_TRANSPORT,
        "constant/physicalProperties": _PHYSICAL_PROPERTIES,
        "constant/g": _G,
        "constant/cloudProperties": generar_cloud_properties(parametros),
        "0/U.air": generar_u_air(parametros),
        "0/p": generar_p(),
        "0/k.air": generar_k_air(parametros),
        "0/omega.air": generar_omega_air(parametros),
        "0/nut.air": generar_nut_air(),
    }
    for relativo, texto in archivos.items():
        with open(os.path.join(ruta, relativo), "w", encoding="utf-8") as f:
            f.write(texto)
    return os.path.abspath(ruta)


def numero_celdas():
    """Calcula el número total de celdas de la malla.

    Devuelve:
        Número entero de celdas: malla completa (40 × 38 × 66) menos
        el bloque sólido de las manos (7 × 12 × 2) = 100.152.
    """
    total = (
        sum(CELDAS_X) * sum(CELDAS_Y) * sum(CELDAS_Z)
        - CELDAS_X[TRAMO_X_MANOS]
        * CELDAS_Y[TRAMO_Y_MANOS]
        * CELDAS_Z[TRAMO_Z_MANOS]
    )
    return total


def main(argv):
    """Punto de entrada del script.

    Parámetros:
        argv: argumentos de línea de comandos; el primero opcional es el
            directorio raíz donde se generan los casos. Opciones:
            ``--angulo`` (grados bajo la horizontal del chorro del
            secador, para los pilotos) y ``--tiempo-final`` (segundos
            simulados, 2 s en los pilotos).

    Devuelve:
        0 si los dos casos se generaron correctamente.
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="Genera los casos OpenFOAM de secador-vs-toalla."
    )
    parser.add_argument(
        "raiz",
        nargs="?",
        default=os.path.dirname(os.path.abspath(__file__)),
        help="directorio raíz donde se generan los casos",
    )
    parser.add_argument(
        "--angulo",
        type=float,
        default=None,
        help="ángulo del chorro del secador bajo la horizontal (grados)",
    )
    parser.add_argument(
        "--tiempo-final",
        type=float,
        default=TIEMPO_FINAL,
        help="tiempo físico simulado en segundos",
    )
    parser.add_argument(
        "--salida",
        choices=("reducida", "completa"),
        default=SALIDA_POR_DEFECTO,
        help="rejilla de salida: reducida (v0.5.0, 0,03 m²) o completa "
        "(v0.4.0, 0,09 m², control para pilotos)",
    )
    args = parser.parse_args(argv[1:])
    for nombre in ("secador", "toalla"):
        ruta = escribir_caso(
            args.raiz, nombre, args.tiempo_final, args.angulo, args.salida
        )
        print("caso %s -> %s" % (nombre, ruta))
    angulo = (
        args.angulo if args.angulo is not None else ANGULO_CHORRO_GRADOS
    )
    print(
        "chorro del secador a %.1f° bajo la horizontal, %.0f m/s; "
        "tiempo final %.1f s; celdas de la malla: %d; "
        "salida %s (%.3f m²)"
        % (
            angulo,
            VELOCIDAD_CHORRO,
            args.tiempo_final,
            numero_celdas(),
            args.salida,
            area_salida_m2(args.salida == "reducida"),
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

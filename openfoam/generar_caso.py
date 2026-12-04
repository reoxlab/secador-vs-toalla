#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generador de los dos casos OpenFOAM del proyecto secador-vs-toalla.

Genera, a partir de una plantilla común, los directorios de caso
``secador/`` (secador de chorro) y ``toalla/`` (toalla de papel) con el
solucionador ``denseParticleFoam`` (OpenFOAM 14, módulo
incompressibleDenseParticleFluid, nube MPPIC).

Geometría (reducida, documentada en docs/modelo.md): un baño de
2,0 m (x) × 1,6 m (y) × 2,4 m (z), un solo bloque por tramo, malla
gruesa de 0,1 m (7 680 celdas). El dispositivo está en la pared x = 0:
el parche ``chorro`` (0,30 m × 0,12 m, a 1,10 m de altura) es la salida
de aire y el punto de inyección de gotas; el parche ``salida`` es la
rejilla de ventilación de la pared opuesta. Todo lo demás son paredes.

Uso:
    python3 generar_caso.py [directorio_raiz]
Si no se da directorio, se usa el directorio del propio script.
"""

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
#: Cortes en y: el tramo central (0,65-0,95 m) centra el aparato.
CORTES_Y = [0.0, 0.65, 0.95, 1.6]
#: Celdas por tramo en y (tamaño ~0,1 m).
CELDAS_Y = [6, 3, 7]
#: Cortes en z: el tramo 1,10-1,22 m es la boca del aparato.
CORTES_Z = [0.0, 1.1, 1.22, 2.1, 2.4]
#: Celdas por tramo en z (tamaño ~0,1 m).
CELDAS_Z = [11, 1, 9, 3]
#: Celdas en x (tamaño 0,1 m).
CELDAS_X = 20
#: Tramo en y del aparato (índice en CORTES_Y).
TRAMO_Y_APARATO = 1
#: Tramo en z del aparato (índice en CORTES_Z).
TRAMO_Z_APARATO = 1
#: Tramo en z de la rejilla de ventilación (índice en CORTES_Z).
TRAMO_Z_SALIDA = 3

# ---------------------------------------------------------------------------
# Parámetros de cada caso (AJUSTADOS, no medidos: ver docs/modelo.md).
# ---------------------------------------------------------------------------

CASOS = {
    "secador": {
        # Velocidad del chorro de aire (m/s): sale de la pared en +x y
        # hacia abajo (-z), como un secador de chorro real. El módulo
        # (~21,6 m/s) es AJUSTADO: los secadores reales superan los
        # 100 m/s en boquilla, pero con malla de 0,1 m eso exigiría un
        # dt diminuto; el chorro sigue dominando el flujo del baño.
        "u_chorro": (18.0, 0.0, -12.0),
        # Velocidad inicial de las gotas inyectadas (m/s): la del chorro.
        "u_inyeccion": (18.0, 0.0, -12.0),
        # Parcelas lagrangianas inyectadas por segundo.
        "parcelas_por_segundo": 2000,
        # Gotas reales que representa cada parcela.
        "n_particula": 500,
        # Duración de la inyección = ciclo de secado (s).
        "duracion_inyeccion": 10.0,
    },
    "toalla": {
        # Casi sin aire: solo una leve corriente (m/s) hacia abajo.
        "u_chorro": (0.2, 0.0, -0.2),
        # Las gotas se desprenden de las manos con poca velocidad.
        "u_inyeccion": (0.1, 0.0, -0.4),
        # La toalla desprende muchas menos gotas que el chorro.
        "parcelas_por_segundo": 400,
        "n_particula": 50,
        "duracion_inyeccion": 10.0,
    },
}

#: Tiempo físico simulado (s): ciclo de secado + 4 s de cola.
TIEMPO_FINAL = 14.0
#: Intervalo entre escrituras de resultados (s).
INTERVALO_ESCRITURA = 0.5
#: Paso de tiempo máximo permitido por el control adaptable (s).
DT_MAX = 0.005
#: Número de Courant máximo del control adaptable.
MAX_CO = 0.5


def _indice_vertice(ix, iy, iz):
    """Devuelve el índice de un vértice de la malla.

    Parámetros:
        ix: índice en x (0 = pared del aparato, 1 = pared opuesta).
        iy: índice en y (0..3, según CORTES_Y).
        iz: índice en z (0..4, según CORTES_Z).

    Devuelve:
        Índice entero único del vértice en la lista de blockMeshDict.
    """
    return (iz * len(CORTES_Y) + iy) * 2 + ix


def generar_block_mesh_dict():
    """Genera el texto de blockMeshDict del baño.

    Construye 12 bloques (3 tramos en y × 4 tramos en z) que cubren todo
    el baño, con los parches ``chorro`` (boca del aparato en x = 0),
    ``salida`` (rejilla en x = 2,0 m) y ``paredes`` (resto).

    Devuelve:
        Texto completo del archivo blockMeshDict (unidades en metros).
    """
    # Vértices: x en {0, LX}, y en CORTES_Y, z en CORTES_Z.
    lineas_vertices = []
    for iz, z in enumerate(CORTES_Z):
        for iy, y in enumerate(CORTES_Y):
            for ix, x in enumerate([0.0, LX]):
                lineas_vertices.append("    (%.3f %.3f %.3f)" % (x, y, z))
    vertices = "\n".join(lineas_vertices)

    bloques = []
    caras_por_parche = {"paredes": [], "chorro": [], "salida": []}
    for iz in range(len(CORTES_Z) - 1):
        for iy in range(len(CORTES_Y) - 1):
            v0 = _indice_vertice(0, iy, iz)
            v1 = _indice_vertice(1, iy, iz)
            v2 = _indice_vertice(1, iy + 1, iz)
            v3 = _indice_vertice(0, iy + 1, iz)
            v4 = _indice_vertice(0, iy, iz + 1)
            v5 = _indice_vertice(1, iy, iz + 1)
            v6 = _indice_vertice(1, iy + 1, iz + 1)
            v7 = _indice_vertice(0, iy + 1, iz + 1)
            bloques.append(
                "    hex (%d %d %d %d %d %d %d %d) (%d %d %d)"
                " simpleGrading (1 1 1)"
                % (
                    v0, v1, v2, v3, v4, v5, v6, v7,
                    CELDAS_X, CELDAS_Y[iy], CELDAS_Z[iz],
                )
            )
            # Caras de contorno del bloque, con la normal hacia fuera.
            # x = 0 (pared del aparato).
            cara = (v0, v4, v7, v3)
            if iy == TRAMO_Y_APARATO and iz == TRAMO_Z_APARATO:
                caras_por_parche["chorro"].append(cara)
            else:
                caras_por_parche["paredes"].append(cara)
            # x = LX (pared opuesta).
            cara = (v1, v2, v6, v5)
            if iy == TRAMO_Y_APARATO and iz == TRAMO_Z_SALIDA:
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

    def _texto_caras(caras):
        """Formatea una lista de caras como líneas de blockMeshDict."""
        return "\n".join(
            "            (%d %d %d %d)" % cara for cara in caras
        )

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
    class       dictionary;
    location    "system";
    object      blockMeshDict;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //
// Baño reducido: 2,0 m (x) x 1,6 m (y) x 2,4 m (z), malla gruesa de 0,1 m.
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
);

// ************************************************************************* //
""" % {
        "vertices": vertices,
        "bloques": "\n".join(bloques),
        "caras_paredes": _texto_caras(caras_por_parche["paredes"]),
        "caras_chorro": _texto_caras(caras_por_parche["chorro"]),
        "caras_salida": _texto_caras(caras_por_parche["salida"]),
    }


def generar_control_dict():
    """Genera el texto de system/controlDict.

    Tiempo final 14 s (10 s de secado + 4 s de cola), paso adaptable con
    Courant máximo 0,5 y escritura cada 0,5 s.

    Devuelve:
        Texto completo del archivo controlDict.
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
    class       dictionary;
    location    "system";
    object      controlDict;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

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
""" % {
        "tfin": TIEMPO_FINAL,
        "maxco": MAX_CO,
        "dtmax": DT_MAX,
        "wint": INTERVALO_ESCRITURA,
    }


def generar_u_air(parametros):
    """Genera el texto de 0/U.air (campo de velocidad del aire).

    Parámetros:
        parametros: diccionario del caso con ``u_chorro`` (m/s).

    Devuelve:
        Texto completo del archivo U.air.
    """
    ux, uy, uz = parametros["u_chorro"]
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
    class       volVectorField;
    location    "0";
    object      U.air;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

dimensions      [velocity];

internalField   uniform (0 0 0);

boundaryField
{
    paredes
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
""" % {"ux": ux, "uy": uy, "uz": uz}


def generar_p():
    """Genera el texto de 0/p (presión cinemática).

    Devuelve:
        Texto completo del archivo p.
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
    class       volScalarField;
    location    "0";
    object      p;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

dimensions      [kinematicPressure];

internalField   uniform 0;

boundaryField
{
    paredes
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


def generar_cloud_properties(parametros):
    """Genera el texto de constant/cloudProperties (nube MPPIC).

    Parámetros:
        parametros: diccionario del caso (inyección, tamaño de gota).

    Devuelve:
        Texto completo del archivo cloudProperties.
    """
    ux, uy, uz = parametros["u_inyeccion"]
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
    class       dictionary;
    location    "constant";
    object      cloudProperties;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //
// Nube MPPIC de gotas de agua (rho = 1000 kg/m3). Distribución de tamaños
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
        modelo1
        {
            type            patchInjection;
            patchName       chorro;
            U0              (%(ux)g %(uy)g %(uz)g);
            nParticle       %(npart)d;
            parcelsPerSecond %(pps)d;
            sizeDistribution
            {
                type            normal;
                Q               0;
                min             10e-6;
                max             100e-6;
                mu              50e-6;
                sigma           15e-6;
            }
            SOI             0;
            duration        %(dur).1f;
        }
    }

    dispersionModel none;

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
""" % {
        "ux": ux,
        "uy": uy,
        "uz": uz,
        "npart": parametros["n_particula"],
        "pps": parametros["parcelas_por_segundo"],
        "dur": parametros["duracion_inyeccion"],
    }


# Archivos fijos (idénticos en ambos casos), copiados del tutorial
# injectionChannel de OpenFOAM 14 y adaptados a este baño.
_FV_SCHEMES = """/*--------------------------------*- C++ -*----------------------------------*\\
  =========                 |
  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\\\    /   O peration     | Website:  https://openfoam.org
    \\\\  /    A nd           | Version:  14
     \\\\/     M anipulation  |
\\*---------------------------------------------------------------------------*/
FoamFile
{
    format      ascii;
    class       dictionary;
    location    "system";
    object      fvSchemes;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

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

// ************************************************************************* //
"""

_FV_SOLUTION = """/*--------------------------------*- C++ -*----------------------------------*\\
  =========                 |
  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\\\    /   O peration     | Website:  https://openfoam.org
    \\\\  /    A nd           | Version:  14
     \\\\/     M anipulation  |
\\*---------------------------------------------------------------------------*/
FoamFile
{
    format      ascii;
    class       dictionary;
    location    "system";
    object      fvSolution;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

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

_MOMENTUM_TRANSPORT = """/*--------------------------------*- C++ -*----------------------------------*\\
  =========                 |
  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\\\    /   O peration     | Website:  https://openfoam.org
    \\\\  /    A nd           | Version:  14
     \\\\/     M anipulation  |
\\*---------------------------------------------------------------------------*/
FoamFile
{
    format      ascii;
    class       dictionary;
    location    "constant";
    object      momentumTransport.air;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

simulationType  laminar;

// ************************************************************************* //
"""

_PHYSICAL_PROPERTIES = """/*--------------------------------*- C++ -*----------------------------------*\\
  =========                 |
  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\\\    /   O peration     | Website:  https://openfoam.org
    \\\\  /    A nd           | Version:  14
     \\\\/     M anipulation  |
\\*---------------------------------------------------------------------------*/
FoamFile
{
    format      ascii;
    class       dictionary;
    location    "constant";
    object      physicalProperties;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

continuousPhaseName air;

rho.air         1.2;

viscosityModel  constant;
nu              1.5e-05;

// ************************************************************************* //
"""

_G = """/*--------------------------------*- C++ -*----------------------------------*\\
  =========                 |
  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\\\    /   O peration     | Website:  https://openfoam.org
    \\\\  /    A nd           | Version:  14
     \\\\/     M anipulation  |
\\*---------------------------------------------------------------------------*/
FoamFile
{
    format      ascii;
    class       uniformDimensionedVectorField;
    location    "constant";
    object      g;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //
// Gravedad terrestre (el tutorial de referencia la pone a cero).

dimensions      [acceleration];
value           (0 0 -9.81);


// ************************************************************************* //
"""

_FUNCTIONS = """/*--------------------------------*- C++ -*----------------------------------*\\
  =========                 |
  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\\\    /   O peration     | Website:  https://openfoam.org
    \\\\  /    A nd           | Version:  14
     \\\\/     M anipulation  |
\\*---------------------------------------------------------------------------*/
FoamFile
{
    format      ascii;
    class       dictionary;
    location    "system";
    object      functions;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //
// Sin funciones de muestreo: el posproceso lee las posiciones
// lagrangianas (foamToVTK) y cuenta las gotas en la zona de respiración.

// ************************************************************************* //
"""


def escribir_caso(raiz, nombre):
    """Escribe el directorio de un caso OpenFOAM completo.

    Parámetros:
        raiz: directorio donde se crea la carpeta del caso.
        nombre: ``"secador"`` o ``"toalla"`` (clave de CASOS).

    Devuelve:
        Ruta absoluta del directorio del caso creado.
    """
    parametros = CASOS[nombre]
    ruta = os.path.join(raiz, nombre)
    for sub in ("0", "constant", "system"):
        os.makedirs(os.path.join(ruta, sub), exist_ok=True)
    archivos = {
        "system/blockMeshDict": generar_block_mesh_dict(),
        "system/controlDict": generar_control_dict(),
        "system/fvSchemes": _FV_SCHEMES,
        "system/fvSolution": _FV_SOLUTION,
        "system/functions": _FUNCTIONS,
        "constant/momentumTransport.air": _MOMENTUM_TRANSPORT,
        "constant/physicalProperties": _PHYSICAL_PROPERTIES,
        "constant/g": _G,
        "constant/cloudProperties": generar_cloud_properties(parametros),
        "0/U.air": generar_u_air(parametros),
        "0/p": generar_p(),
    }
    for relativo, texto in archivos.items():
        with open(os.path.join(ruta, relativo), "w", encoding="utf-8") as f:
            f.write(texto)
    return os.path.abspath(ruta)


def numero_celdas():
    """Calcula el número total de celdas de la malla.

    Devuelve:
        Número entero de celdas (20 × 16 × 24 = 7680).
    """
    return CELDAS_X * sum(CELDAS_Y) * sum(CELDAS_Z)


def main(argv):
    """Punto de entrada del script.

    Parámetros:
        argv: argumentos de línea de comandos; el primero opcional es el
            directorio raíz donde se generan los casos.

    Devuelve:
        0 si los dos casos se generaron correctamente.
    """
    raiz = argv[1] if len(argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    for nombre in ("secador", "toalla"):
        ruta = escribir_caso(raiz, nombre)
        print("caso %s -> %s" % (nombre, ruta))
    print("celdas de la malla: %d" % numero_celdas())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

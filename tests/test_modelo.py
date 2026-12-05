"""Tests del modelo v0.5.0 de secador-vs-toalla.

Verifican las decisiones de modelo que la v0.5.0 no debe romper:
el chorro va a velocidad real (>100 m/s) y apunta a las manos, el
total de agua inyectada sigue atado a la película de unas manos
mojadas (~1 mL por secado, sin inflar nParticle), la malla fina
local está en el penacho (0,025 m) y la salida está reducida a un
tercio (0,03 m²). Son guardas contra falsear el veredicto: si alguno
de estos números cambia, la calibración ya no es comparable con
v0.3.0/v0.4.0.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "openfoam"))

import generar_caso
import postprocesar

#: Velocidad mínima del chorro del secador (m/s): velocidad real.
MIN_VELOCIDAD_CHORRO = 100.0
#: Agua máxima por secado (mL): película de unas manos mojadas (~1 mL).
MAX_AGUA_ML = 1.0
#: Agua mínima por secado (mL): el modelo debe inyectar agua de verdad.
MIN_AGUA_ML = 0.1
#: Diámetro medio de gota (m) de la distribución normal.
DIAMETRO_MEDIO_M = 50e-6
#: Celdas de la malla v0.5.0 (40 x 38 x 66 menos las manos; igual que v0.3.0
#: y v0.4.0: el corte extra en z = 2,30 m parte un tramo en dos sin
#: cambiar el total).
CELDAS_V050 = 100152


def _modulo(vector):
    """Devuelve el módulo de un vector (m/s)."""
    return math.sqrt(sum(c * c for c in vector))


def _agua_ml_por_secado(parametros):
    """Calcula el agua inyectada en un secado (mL).

    Parámetros:
        parametros: diccionario del caso en generar_caso.CASOS.

    Devuelve:
        Mililitros de agua: gotas totales (parcelas/s x gotas/parcela
        x duración, sumando chorro y cono) por el volumen de una gota
        de 50 µm de diámetro.
    """
    volumen_gota_m3 = 4.0 / 3.0 * math.pi * (DIAMETRO_MEDIO_M / 2.0) ** 3
    gotas = 0.0
    if parametros["parcelas_por_segundo"]:
        gotas += (
            parametros["parcelas_por_segundo"]
            * parametros["n_particula"]
            * parametros["duracion_inyeccion"]
        )
    gotas += (
        parametros["pps_manos"]
        * parametros["n_particula_manos"]
        * parametros["duracion_inyeccion"]
    )
    return gotas * volumen_gota_m3 * 1e6


def test_chorro_secador_a_velocidad_real():
    """El chorro del secador supera los 100 m/s (v0.3.0)."""
    velocidad = _modulo(generar_caso.CASOS["secador"]["u_chorro"])
    assert velocidad > MIN_VELOCIDAD_CHORRO, (
        "chorro del secador %.1f m/s, debe superar %.0f m/s"
        % (velocidad, MIN_VELOCIDAD_CHORRO)
    )
    # Las gotas del chorro nacen con la velocidad del aire.
    assert generar_caso.CASOS["secador"]["u_inyeccion"] == (
        generar_caso.CASOS["secador"]["u_chorro"]
    )


def test_chorro_apunta_a_las_manos():
    """El eje del chorro choca con la cara superior de las manos (v0.4.0)."""
    angulo = generar_caso.ANGULO_CHORRO_GRADOS
    ux, _uy, uz = generar_caso.CASOS["secador"]["u_chorro"]
    assert ux > 0 and uz < 0, "el chorro debe salir hacia +x y hacia abajo"
    # El eje sale del centro de la boca (x = 0, z = 1,16 m) y baja con
    # el ángulo dado: llega a z = 0,90 m (cara superior de las manos)
    # en x = 0,26 / tan(ángulo), que debe caer dentro de las manos
    # (x 0-0,35 m); en v0.3.0 (34°) caía en x = 0,39 m, fuera de ellas.
    x_impacto = 0.26 / math.tan(math.radians(angulo))
    assert 0.0 < x_impacto < 0.35, (
        "el chorro impacta en x = %.2f m, fuera de las manos" % x_impacto
    )
    # El vector declarado es el del ángulo declarado.
    assert generar_caso.vector_chorro(angulo) == generar_caso.CASOS[
        "secador"
    ]["u_chorro"]


def test_agua_inyectada_sin_inventar():
    """El agua inyectada sigue siendo ~0,65 mL por secado."""
    agua = _agua_ml_por_secado(generar_caso.CASOS["secador"])
    assert MIN_AGUA_ML < agua < MAX_AGUA_ML, (
        "agua del secador %.3f mL fuera de [%.1f, %.1f] mL" % (agua, MIN_AGUA_ML, MAX_AGUA_ML)
    )
    # El total no cambió respecto a v0.2.0 (10^7 gotas por secado).
    assert abs(agua - 0.654) < 0.01, "agua del secador %.3f mL, debe ser 0,654 mL" % agua


def test_malla_fina_local_en_el_penacho():
    """La malla tiene 100.152 celdas con 0,025 m en el penacho."""
    assert generar_caso.numero_celdas() == CELDAS_V050
    # Banda central en y (0,65-0,95 m) a 0,025 m: 12 celdas en 0,30 m.
    assert generar_caso.CELDAS_Y[1] == 12
    # Tramos en z del penacho a 0,025 m: 0,90-1,10 m (8) y 1,22-1,80 m (23).
    assert generar_caso.CELDAS_Z[2] == 8
    assert generar_caso.CELDAS_Z[4] == 23
    # La boca (1,10-1,22 m) queda con 5 celdas (0,024 m).
    assert generar_caso.CELDAS_Z[3] == 5


def test_salida_reducida_a_un_tercio():
    """La salida v0.5.0 mide 0,03 m² (un tercio de los 0,09 m² de v0.4.0)."""
    reducida = generar_caso.area_salida_m2(reducida=True)
    assert abs(reducida - 0.03) < 1e-9, (
        "salida reducida %.4f m², debe ser 0,03 m²" % reducida
    )
    completa = generar_caso.area_salida_m2(reducida=False)
    assert abs(completa - 0.09) < 1e-9, (
        "salida completa %.4f m², debe ser 0,09 m²" % completa
    )
    # La salida por defecto es la reducida (v0.5.0).
    assert generar_caso.SALIDA_POR_DEFECTO == "reducida"
    # El corte extra en z = 2,30 m no cambia el total de celdas.
    assert generar_caso.numero_celdas() == CELDAS_V050


def test_toalla_sin_chorro():
    """La toalla sigue sin chorro de aire ni inyección en la boca."""
    assert generar_caso.CASOS["toalla"]["u_inyeccion"] is None
    assert generar_caso.CASOS["toalla"]["parcelas_por_segundo"] == 0


def test_npz_alinea_instantes_con_tiempos():
    """El NPZ alinea p<i>/n<i> con tiempos[i] (orden cronológico).

    Los archivos cloud_<paso>.vtk no ordenan cronológicamente con
    glob (p. ej. cloud_17972.vtk va antes que cloud_1798.vtk), así que
    sin ordenar por tiempo simulado las claves p<i>/n<i> del NPZ no
    corresponden a tiempos[i] y el render dibuja la nube en instantes
    equivocados (error corregido en postprocesar.py, v0.3.0). La
    comprobación es doble: en el instante final (14 s) hay submuestra
    (el NPZ guarda como mucho 6.000 parcelas de un dominio con más),
    así que se exige una banda ancha alrededor del valor medido en
    v0.5.0 (3.000 gotas; CSV 3.500); en el pico (10,5 s en v0.5.0)
    también hay submuestra, así que se exige una banda ancha alrededor
    del valor medido (5.500 gotas; CSV 10.500). La submuestra es
    ruidosa: el NPZ guarda ~6.000 de ~11.000 parcelas en el aire, así
    que en el pico solo recoge ~la mitad de las gotas de la zona y el
    valor fluctúa ±2.500 gotas entre instantes vecinos; la banda coge
    un desalineado grueso (el desalineado daba 12.000 en v0.3.0), no
    un desplazamiento de un solo instante.
    """
    import numpy as np

    from conftest import SERIES

    datos = np.load(os.path.join(SERIES, "posiciones_secador.npz"))
    tiempos = datos["tiempos"]
    assert len(tiempos) == 29, "el NPZ debe tener 29 instantes"
    assert np.all(np.diff(tiempos) > 0), "tiempos del NPZ no crecientes"
    serie = np.genfromtxt(
        os.path.join(SERIES, "secador.csv"),
        delimiter=",",
        names=True,
    )
    gotas_csv = {
        float(t): float(g)
        for t, g in zip(serie["t_s"], serie["gotas_zona"])
    }

    def gotas_en_zona_npz(indice):
        """Cuenta las gotas en zona del instante i del NPZ."""
        puntos = datos["p%d" % indice]
        n_particula = datos["n%d" % indice]
        return postprocesar.concentracion_en_zona(puntos, n_particula)[1]

    # Instante final (14 s): con submuestra en v0.5.0, banda ancha
    # alrededor de 3.000 (CSV 3.500).
    indice_final = int(np.argmin(np.abs(tiempos - 14.0)))
    assert abs(tiempos[indice_final] - 14.0) < 0.01
    gotas_final = gotas_en_zona_npz(indice_final)
    assert 1000.0 < gotas_final < 5000.0, (
        "NPZ final %.0f gotas en zona, fuera de [1.000, 5.000]"
        % gotas_final
    )
    # Pico (10,5 s en v0.5.0): con submuestra, banda ancha alrededor
    # de 5.500 (CSV 10.500).
    indice_pico = int(np.argmin(np.abs(tiempos - 10.5)))
    assert abs(tiempos[indice_pico] - 10.5) < 0.01
    gotas_pico = gotas_en_zona_npz(indice_pico)
    assert 3500.0 < gotas_pico < 7500.0, (
        "NPZ pico %.0f gotas en zona, fuera de [3.500, 7.500]" % gotas_pico
    )


def test_sonda_penacho_volumen_25_litros():
    """La sonda del penacho mide ~25 L (v0.6.0, ver §15.6)."""
    volumen = postprocesar.volumen_sonda_litros()
    assert abs(volumen - 25.2) < 0.01, (
        "volumen de la sonda %.2f L, debe ser 25,2 L" % volumen
    )
    assert abs(postprocesar.VOLUMEN_SONDA_LITROS - 25.2) < 1e-9
    # La caja es de 0,30 x 0,30 x 0,28 m.
    (x0, x1), (y0, y1), (z0, z1) = postprocesar.SONDA_PENACHO
    assert abs((x1 - x0) - 0.30) < 1e-9
    assert abs((y1 - y0) - 0.30) < 1e-9
    assert abs((z1 - z0) - 0.28) < 1e-9


def test_sonda_penacho_en_aire_libre_y_en_el_penacho():
    """La sonda está en aire libre, en la banda del aparato, y el eje
    del chorro la cruza en diagonal (v0.6.0)."""
    (x0, x1), (y0, y1), (z0, z1) = postprocesar.SONDA_PENACHO
    # Toda por encima de las manos (su cara superior está en z = 0,90 m):
    # ningún punto de la sonda es sólido, así que el volumen geométrico
    # es el volumen de aire libre y la concentración no se infla.
    assert z0 >= 0.90, "la sonda baja a z = %.2f m, dentro de las manos" % z0
    # Misma banda en y que el aparato y las manos (0,65-0,95 m).
    assert (y0, y1) == (0.65, 0.95)
    # Pegada a la pared del chorro, sin tocar el parche (x >= 0,05 m),
    # y dentro del tramo de las manos en x (0-0,35 m).
    assert x0 >= 0.05 and x1 <= 0.35
    # El eje del chorro sale del centro de la boca (x = 0, z = 1,16 m)
    # con el ángulo declarado y cruza la sonda: entra por x0 a una z
    # dentro de la sonda y sale por el fondo (z = 0,90 m) antes de x1.
    angulo = generar_caso.ANGULO_CHORRO_GRADOS
    z_entrada = 1.16 - x0 * math.tan(math.radians(angulo))
    assert z0 < z_entrada < z1, (
        "el eje del chorro entra en la sonda a z = %.3f m, fuera de "
        "[%.2f, %.2f] m" % (z_entrada, z0, z1)
    )
    x_salida = (1.16 - z0) / math.tan(math.radians(angulo))
    assert x0 < x_salida < x1, (
        "el eje del chorro sale de la sonda en x = %.3f m, fuera de "
        "[%.2f, %.2f] m" % (x_salida, x0, x1)
    )


def test_sonda_no_cambia_el_modelo():
    """Medir en pequeño no cambia el modelo: misma malla, mismo chorro,
    misma salida reducida y misma agua que la v0.5.0 (v0.6.0)."""
    assert generar_caso.numero_celdas() == CELDAS_V050
    assert generar_caso.SALIDA_POR_DEFECTO == "reducida"
    assert abs(generar_caso.area_salida_m2(reducida=True) - 0.03) < 1e-9
    assert generar_caso.ANGULO_CHORRO_GRADOS == 40

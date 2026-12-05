"""Tests de calibración de la simulación secador-vs-toalla.

Compara los números medidos por la simulación (``series/resumen.json``)
con las referencias del reel original (AeroJAX CFD). Tolerancias
documentadas:

- Pico del secador: dentro de un factor 2 de la referencia
  (9.750-39.000 gotas/L). La escala absoluta depende del caudal de
  gotas inyectado, que es un parámetro AJUSTADO (ver docs/modelo.md),
  no una medición; lo que la simulación aporta es la dispersión.
- Pico de la toalla: por debajo de 2.000 gotas/L (no supera el orden
  de magnitud de la referencia de 875 gotas/L). El modelo reducido no
  resuelve el fondo ambiental del baño, así que la toalla sale más
  baja que en el reel.
- Cociente final secador/toalla: al menos 10× (dirección correcta y
  mismo orden de magnitud que los 37× del reel). El modelo reducido da
  un cociente mayor porque las gotas de la toalla caen al suelo y casi
  no llegan a la zona de respiración; la referencia incluye fondo
  ambiental y dispersión que el modelo no resuelve.
"""
import json
import os

import numpy as np
import pytest

from conftest import (
    REF_COCIENTE_FINAL,
    REF_FINAL_SECADOR,
    REF_FINAL_TOALLA,
    REF_PICO_SECADOR,
    REF_PICO_TOALLA,
    SERIES,
)

#: Factor de tolerancia del pico del secador (×2 / ÷2).
TOLERANCIA_PICO = 2.0
#: Pico máximo permitido para la toalla (gotas/L).
MAX_PICO_TOALLA = 2000.0
#: Cociente final mínimo aceptado (el reel dice ~37×).
MIN_COCIENTE_FINAL = 10.0


def cargar_resumen():
    """Lee el resumen con los valores medidos de la simulación.

    Devuelve:
        Diccionario con ``secador``, ``toalla`` y los cocientes.
    """
    ruta = os.path.join(SERIES, "resumen.json")
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def cargar_serie(nombre):
    """Lee una serie temporal CSV.

    Parámetros:
        nombre: ``"secador"`` o ``"toalla"``.

    Devuelve:
        Array estructurado con las columnas del CSV.
    """
    return np.genfromtxt(
        os.path.join(SERIES, "%s.csv" % nombre),
        delimiter=",",
        names=True,
    )


def test_series_cubren_el_ciclo_completo():
    """Las series cubren de 0 a 14 s con concentraciones no negativas."""
    for nombre in ("secador", "toalla"):
        serie = cargar_serie(nombre)
        assert serie["t_s"][0] <= 0.6, "la serie %s no empieza cerca de 0" % nombre
        assert serie["t_s"][-1] >= 13.5, "la serie %s no llega a 14 s" % nombre
        assert (serie["concentracion_gotas_L"] >= 0).all()


def test_pico_secador_en_factor_dos():
    """El pico del secador está dentro de un factor 2 de 19.500 gotas/L."""
    resumen = cargar_resumen()
    pico = resumen["secador"]["pico_gotas_L"]
    assert REF_PICO_SECADOR / TOLERANCIA_PICO <= pico <= (
        REF_PICO_SECADOR * TOLERANCIA_PICO
    ), "pico secador %.1f fuera de [%.0f, %.0f]" % (
        pico,
        REF_PICO_SECADOR / TOLERANCIA_PICO,
        REF_PICO_SECADOR * TOLERANCIA_PICO,
    )


def test_pico_toalla_no_supera_el_orden_de_magnitud():
    """El pico de la toalla no supera 2.000 gotas/L (ref. 875)."""
    resumen = cargar_resumen()
    pico = resumen["toalla"]["pico_gotas_L"]
    assert pico <= MAX_PICO_TOALLA, (
        "pico toalla %.1f supera %.0f" % (pico, MAX_PICO_TOALLA)
    )
    assert pico < resumen["secador"]["pico_gotas_L"]


def test_cociente_final_al_menos_diez():
    """El cociente final secador/toalla es al menos 10× (ref. ~37×)."""
    resumen = cargar_resumen()
    cociente = resumen["cociente_final"]
    assert cociente >= MIN_COCIENTE_FINAL, (
        "cociente final %.1f menor que %.0f" % (cociente, MIN_COCIENTE_FINAL)
    )


def test_valores_finales_con_sentido():
    """Al final del ciclo el secador sigue por encima de la toalla."""
    resumen = cargar_resumen()
    assert (
        resumen["secador"]["final_gotas_L"]
        > resumen["toalla"]["final_gotas_L"]
    )
    # El secador no se vacía de golpe al terminar el ciclo: retiene
    # al menos la mitad de su valor final de referencia en orden de
    # magnitud (no se exige el valor exacto, solo que no colapse).
    assert resumen["secador"]["final_gotas_L"] > 0.1 * REF_FINAL_SECADOR
    assert resumen["toalla"]["final_gotas_L"] < 5.0 * REF_FINAL_TOALLA


def test_serie_sonda_existe_y_cubre_el_ciclo():
    """La serie de la sonda existe y cubre de 0 a 14 s (v0.6.0)."""
    for nombre in ("secador", "toalla"):
        ruta = os.path.join(SERIES, "sonda_%s.csv" % nombre)
        assert os.path.isfile(ruta), "falta %s" % ruta
        serie = np.genfromtxt(ruta, delimiter=",", names=True)
        assert len(serie["t_s"]) == 29, (
            "la sonda %s debe tener 29 instantes" % nombre
        )
        assert serie["t_s"][0] <= 0.6
        assert serie["t_s"][-1] >= 13.5
        assert (serie["concentracion_gotas_L"] >= 0).all()
        assert (serie["gotas_sonda"] >= 0).all()


def test_pico_sonda_en_tolerancia():
    """El pico de la sonda del penacho entra en [9.750, 39.000].

    Es LA pregunta de la v0.6.0 (§15.6): si el reel mide en pequeño,
    su número (19.500 gotas/L) debe aparecer en una sonda de ~25 L en
    el penacho con el mismo modelo y la misma agua. Si este test falla,
    la sonda pequeña tampoco alcanza el orden del reel y la refutación
    se refuerza: ni en 160 L ni en 25 L el modelo llega a miles.
    """
    resumen = cargar_resumen()
    pico = resumen["secador"]["pico_sonda_gotas_L"]
    assert REF_PICO_SECADOR / TOLERANCIA_PICO <= pico <= (
        REF_PICO_SECADOR * TOLERANCIA_PICO
    ), "pico sonda %.1f fuera de [%.0f, %.0f]" % (
        pico,
        REF_PICO_SECADOR / TOLERANCIA_PICO,
        REF_PICO_SECADOR * TOLERANCIA_PICO,
    )


def test_sonda_mas_densa_que_la_zona():
    """El pico de la sonda supera al de la zona de respiración.

    La sonda está en el penacho, entre la boca y las manos, donde se
    inyectan las gotas; si midiera menos que la zona (160 L, lejos del
    chorro), estaría mal colocada. No se exige cuánto más: solo que el
    penacho sea más denso que la zona, como debe ser.
    """
    resumen = cargar_resumen()
    assert (
        resumen["secador"]["pico_sonda_gotas_L"]
        > resumen["secador"]["pico_gotas_L"]
    ), "la sonda (%.1f) no supera a la zona (%.1f)" % (
        resumen["secador"]["pico_sonda_gotas_L"],
        resumen["secador"]["pico_gotas_L"],
    )
    assert resumen["volumen_sonda_L"] == pytest.approx(25.2)

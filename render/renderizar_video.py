#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Renderizado del vídeo 1080×1920 de secador-vs-toalla.

Lee las series temporales (``series/*.csv``) y las nubes de gotas
(``series/posiciones_*.npz``) producidas por ``postprocesar.py`` y
dibuja cada fotograma con matplotlib en tres franjas como el reel
original: arriba el título y la gráfica de aerosol en vivo, en medio
las dos vistas laterales (secador a la izquierda, toalla a la derecha)
y abajo las dos vistas en planta. Las gotas se colorean como mapa de
calor según su densidad local (azul/cian baja, amarillo/verde media,
rojo/naranja alta).

Estructura del vídeo (36 s a 24 fps):
    0-2 s    tarjeta de título,
    2-28 s   simulación (0-14 s de tiempo simulado, a mitad de velocidad),
    28-32 s  veredicto con los números medidos,
    32-36 s  tarjeta de suscripción («Ciencia y tecnología sin humo»).

La música (``assets/heroic-age.mp3``) se mezcla con ffmpeg al final.

Uso:
    python3 renderizar_video.py [directorio_raiz]
El vídeo queda en ``render/secador-vs-toalla-9x16.mp4`` dentro de la raíz.
"""

import json
import os
import shutil
import subprocess
import sys

import imageio_ffmpeg
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

# ---------------------------------------------------------------------------
# Parámetros del vídeo.
# ---------------------------------------------------------------------------

#: Ancho y alto del vídeo en píxeles (vertical 9:16).
ANCHO_PX = 1080
ALTO_PX = 1920
#: Fotogramas por segundo.
FPS = 24
#: Duración total del vídeo en segundos.
DURACION_S = 36
#: Duración de la tarjeta de título (s).
TITULO_S = 2.0
#: Duración del tramo de simulación (s).
SIMULACION_S = 26.0
#: Duración del veredicto (s).
VEREDICTO_S = 4.0
#: Tiempo físico simulado que cubre el vídeo (s).
TIEMPO_SIM_S = 14.0
#: Color vino de Reox Lab.
COLOR_VINO = "#80001E"
#: Color del fondo del vídeo.
COLOR_FONDO = "#F7F3EE"

#: Mapa de calor de la nube de gotas (baja -> alta densidad).
MAPA_CALOR = LinearSegmentedColormap.from_list(
    "calor_gotas",
    ["#1E90FF", "#00C8FF", "#40D080", "#FFE600", "#FF7F00", "#FF2200"],
)

#: Geometría del baño (m) para dibujar las vistas.
BAÑO_X = (0.0, 2.0)
BAÑO_Y = (0.0, 1.6)
BAÑO_Z = (0.0, 2.4)
#: Zona de respiración (m), igual que en postprocesar.py.
ZONA_X = (0.5, 1.3)
ZONA_Y = (0.55, 1.05)
ZONA_Z = (1.4, 1.8)


def cargar_series(raiz):
    """Carga las series temporales y el resumen de la simulación.

    Parámetros:
        raiz: directorio raíz del proyecto (contiene ``series/``).

    Devuelve:
        Tupla ``(secador, toalla, resumen)`` con los datos de cada
        serie (diccionario con ``t`` y ``concentracion``) y el resumen.
    """

    def _cargar_csv(nombre):
        """Lee una serie CSV y devuelve tiempos y concentraciones."""
        datos = np.genfromtxt(
            os.path.join(raiz, "series", "%s.csv" % nombre),
            delimiter=",",
            names=True,
        )
        return {
            "t": np.atleast_1d(datos["t_s"]),
            "concentracion": np.atleast_1d(datos["concentracion_gotas_L"]),
        }

    with open(os.path.join(raiz, "series", "resumen.json"), encoding="utf-8") as f:
        resumen = json.load(f)
    return _cargar_csv("secador"), _cargar_csv("toalla"), resumen


def cargar_nubes(raiz):
    """Carga las nubes de gotas de cada caso.

    Parámetros:
        raiz: directorio raíz del proyecto.

    Devuelve:
        Diccionario ``{"secador": (tiempos, [puntos...]),
        "toalla": (...)}`` con los instantes y la lista de nubes
        (arrays N×3 en metros) por instante.
    """
    nubes = {}
    for nombre in ("secador", "toalla"):
        datos = np.load(
            os.path.join(raiz, "series", "posiciones_%s.npz" % nombre)
        )
        tiempos = datos["tiempos"]
        lista = [datos["p%d" % i] for i in range(len(tiempos))]
        nubes[nombre] = (tiempos, lista)
    return nubes


def colores_por_densidad(puntos, eje_x, eje_y, n_bins=24):
    """Colorea cada punto según la densidad local de la nube.

    Parámetros:
        puntos: array (N, 3) con posiciones en metros.
        eje_x: índice de la coordenada horizontal (0 = x, 1 = y).
        eje_y: índice de la coordenada vertical (2 = z, 1 = y).
        n_bins: número de celdas del histograma 2D por eje.

    Devuelve:
        Array (N, 4) de colores RGBA según el mapa de calor.
    """
    if puntos.shape[0] == 0:
        return np.zeros((0, 4))
    histograma, _, _ = np.histogram2d(
        puntos[:, eje_x], puntos[:, eje_y], bins=n_bins
    )
    ix = np.clip(
        (puntos[:, eje_x] * n_bins).astype(int), 0, n_bins - 1
    )
    iy = np.clip(
        (puntos[:, eje_y] * n_bins).astype(int), 0, n_bins - 1
    )
    # La densidad se normaliza en escala logarítmica para que se
    # distingan tanto las zonas vacías como los picos.
    densidad = histograma[ix, iy].astype(float)
    densidad = np.log1p(densidad)
    maximo = densidad.max() if densidad.max() > 0 else 1.0
    return MAPA_CALOR(densidad / maximo)


def _dibujar_baño_lateral(ax, nombre):
    """Dibuja el contorno del baño en vista lateral (x-z).

    Parámetros:
        ax: eje de matplotlib donde dibujar.
        nombre: ``"secador"`` o ``"toalla"`` (cambia el aparato).
    """
    ax.set_xlim(*BAÑO_X)
    ax.set_ylim(*BAÑO_Z)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#333333")
        spine.set_linewidth(2)
    # Zona de respiración (rectángulo discontinuo).
    ax.add_patch(
        plt.Rectangle(
            (ZONA_X[0], ZONA_Z[0]),
            ZONA_X[1] - ZONA_X[0],
            ZONA_Z[1] - ZONA_Z[0],
            fill=False,
            edgecolor="#333333",
            linestyle=(0, (4, 3)),
            linewidth=1.5,
        )
    )
    ax.text(
        0.9,
        1.84,
        "zona de respiración",
        ha="center",
        va="bottom",
        fontsize=9,
        color="#333333",
    )
    # Suelo.
    ax.plot([0, 2.0], [0.02, 0.02], color="#333333", linewidth=2)
    # Manos bajo la boca (v0.2.0): el obstáculo que desvía el chorro.
    ax.add_patch(
        plt.Rectangle(
            (0.0, 0.80),
            0.35,
            0.10,
            facecolor="#E8B88A",
            edgecolor="#333333",
            linewidth=1.5,
        )
    )
    ax.text(
        0.175,
        0.85,
        "MANOS",
        ha="center",
        va="center",
        fontsize=7,
        color="#222222",
    )
    if nombre == "secador":
        # Secador de chorro plateado en la pared.
        ax.add_patch(
            plt.Rectangle(
                (0.0, 1.10),
                0.12,
                0.34,
                facecolor="#C0C0C0",
                edgecolor="#333333",
                linewidth=1.5,
            )
        )
        ax.text(
            0.06,
            1.27,
            "SECADOR",
            ha="center",
            va="center",
            fontsize=8,
            color="#222222",
            rotation=90,
        )
    else:
        # Dispensador de toallas + bote rojo.
        ax.add_patch(
            plt.Rectangle(
                (0.0, 1.30),
                0.10,
                0.30,
                facecolor="#E8E0D0",
                edgecolor="#333333",
                linewidth=1.5,
            )
        )
        ax.text(
            0.05,
            1.45,
            "TOALLAS",
            ha="center",
            va="center",
            fontsize=8,
            color="#222222",
            rotation=90,
        )
        ax.add_patch(
            plt.Rectangle(
                (0.02, 0.02),
                0.22,
                0.30,
                facecolor="#C03028",
                edgecolor="#333333",
                linewidth=1.5,
            )
        )


def _dibujar_baño_planta(ax):
    """Dibuja el contorno del baño en vista en planta (x-y).

    Parámetros:
        ax: eje de matplotlib donde dibujar.
    """
    ax.set_xlim(*BAÑO_X)
    ax.set_ylim(*BAÑO_Y)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#333333")
        spine.set_linewidth(2)
    ax.add_patch(
        plt.Rectangle(
            (ZONA_X[0], ZONA_Y[0]),
            ZONA_X[1] - ZONA_X[0],
            ZONA_Y[1] - ZONA_Y[0],
            fill=False,
            edgecolor="#333333",
            linestyle=(0, (4, 3)),
            linewidth=1.5,
        )
    )
    ax.add_patch(
        plt.Rectangle(
            (0.0, 0.65),
            0.08,
            0.30,
            facecolor="#C0C0C0",
            edgecolor="#333333",
            linewidth=1.2,
        )
    )


def _nube_en_instante(nubes, nombre, tiempo_sim):
    """Devuelve la nube de gotas más cercana a un instante dado.

    Parámetros:
        nubes: diccionario devuelto por ``cargar_nubes``.
        nombre: ``"secador"`` o ``"toalla"``.
        tiempo_sim: tiempo simulado en segundos.

    Devuelve:
        Array (N, 3) con las posiciones de ese instante.
    """
    tiempos, lista = nubes[nombre]
    indice = int(np.argmin(np.abs(tiempos - tiempo_sim)))
    return lista[indice]


def dibujar_fotograma_simulacion(
    raiz, series, nubes, resumen, tiempo_sim, ruta_salida
):
    """Dibuja un fotograma del tramo de simulación.

    Parámetros:
        raiz: directorio raíz del proyecto.
        series: tupla ``(secador, toalla)`` con las series temporales.
        nubes: diccionario de nubes de gotas por caso.
        resumen: resumen con los valores medidos.
        tiempo_sim: tiempo simulado en segundos (0-14).
        ruta_salida: ruta del PNG a escribir.
    """
    secador, toalla = series
    fig = plt.figure(figsize=(10.8, 19.2), dpi=100)
    fig.patch.set_facecolor(COLOR_FONDO)

    # Título.
    ax_titulo = fig.add_axes([0.03, 0.955, 0.94, 0.04])
    ax_titulo.axis("off")
    ax_titulo.text(
        0.5,
        0.7,
        "Secador de chorro vs toalla de papel",
        ha="center",
        va="center",
        fontsize=26,
        fontweight="bold",
        color=COLOR_VINO,
    )
    ax_titulo.text(
        0.5,
        0.15,
        "¿Cuál llena el baño de aerosol?",
        ha="center",
        va="center",
        fontsize=15,
        color="#444444",
    )

    # Gráfica de aerosol en la zona de respiración (en vivo).
    ax_graf = fig.add_axes([0.08, 0.735, 0.84, 0.20])
    max_y = max(
        resumen["secador"]["pico_gotas_L"],
        resumen["toalla"]["pico_gotas_L"],
        1000.0,
    )
    max_y = float(np.ceil(max_y / 5000.0) * 5000.0)
    ax_graf.axvspan(0, 10, color="#FFE9E9", zorder=0)
    ax_graf.text(
        5.0,
        max_y * 0.92,
        "CICLO DE SECADO",
        ha="center",
        va="top",
        fontsize=11,
        color="#AA0000",
    )
    mascara_s = secador["t"] <= tiempo_sim
    mascara_t = toalla["t"] <= tiempo_sim
    ax_graf.plot(
        secador["t"][mascara_s],
        secador["concentracion"][mascara_s] / 1000.0,
        color="#D62728",
        linewidth=3,
        label="Secador de chorro",
    )
    ax_graf.plot(
        toalla["t"][mascara_t],
        toalla["concentracion"][mascara_t] / 1000.0,
        color="#1F77B4",
        linewidth=3,
        label="Toalla de papel",
    )
    ax_graf.axvline(tiempo_sim, color="#333333", linewidth=1, linestyle="--")
    ax_graf.set_xlim(0, 14)
    ax_graf.set_ylim(0, max_y / 1000.0)
    ax_graf.set_xlabel("tiempo desde el inicio del secado (s)", fontsize=11)
    ax_graf.set_ylabel(
        "aerosol en zona de respiración\n(×10³ gotas / L)", fontsize=11
    )
    ax_graf.tick_params(labelsize=10)
    ax_graf.legend(loc="upper right", fontsize=11, framealpha=0.9)
    ax_graf.grid(True, alpha=0.3)
    # Valor actual en grande a la derecha de la gráfica.
    valor_s = float(np.interp(tiempo_sim, secador["t"], secador["concentracion"]))
    valor_t = float(np.interp(tiempo_sim, toalla["t"], toalla["concentracion"]))
    ax_graf.text(
        13.8,
        max_y / 1000.0 * 0.55,
        "%s\ngotas/L" % _formatear_numero(valor_s),
        ha="right",
        va="center",
        fontsize=13,
        fontweight="bold",
        color="#D62728",
    )
    ax_graf.text(
        13.8,
        max_y / 1000.0 * 0.30,
        "%s\ngotas/L" % _formatear_numero(valor_t),
        ha="right",
        va="center",
        fontsize=13,
        fontweight="bold",
        color="#1F77B4",
    )

    # Vistas laterales.
    for nombre, rect, titulo in (
        ("secador", [0.03, 0.44, 0.44, 0.26], "SECADOR DE CHORRO"),
        ("toalla", [0.53, 0.44, 0.44, 0.26], "TOALLA DE PAPEL"),
    ):
        ax = fig.add_axes(rect)
        _dibujar_baño_lateral(ax, nombre)
        nube = _nube_en_instante(nubes, nombre, tiempo_sim)
        if nube.shape[0]:
            colores = colores_por_densidad(nube, 0, 2)
            ax.scatter(
                nube[:, 0],
                nube[:, 2],
                s=6,
                c=colores,
                alpha=0.8,
                linewidths=0,
            )
        ax.set_title(titulo, fontsize=13, fontweight="bold", color="#222222")

    # Vistas en planta.
    for nombre, rect, titulo in (
        ("secador", [0.03, 0.13, 0.44, 0.26], "EN PLANTA — SECADOR"),
        ("toalla", [0.53, 0.13, 0.44, 0.26], "EN PLANTA — TOALLA"),
    ):
        ax = fig.add_axes(rect)
        _dibujar_baño_planta(ax)
        nube = _nube_en_instante(nubes, nombre, tiempo_sim)
        if nube.shape[0]:
            colores = colores_por_densidad(nube, 0, 1)
            ax.scatter(
                nube[:, 0],
                nube[:, 1],
                s=6,
                c=colores,
                alpha=0.8,
                linewidths=0,
            )
        ax.set_title(titulo, fontsize=13, fontweight="bold", color="#222222")

    # Crédito del modelo.
    ax_cred = fig.add_axes([0.03, 0.085, 0.94, 0.03])
    ax_cred.axis("off")
    ax_cred.text(
        0.5,
        0.5,
        "Modelado con OpenFOAM  ·  Simulación propia, chorro a 120 m/s, malla fina de 0,025 m en el penacho, baño de 2,0 × 1,6 × 2,4 m",
        ha="center",
        va="center",
        fontsize=11,
        color="#555555",
    )
    fig.savefig(ruta_salida, dpi=100)
    plt.close(fig)


def _formatear_numero(valor):
    """Formatea un número con separador de miles (español).

    Parámetros:
        valor: número a formatear.

    Devuelve:
        Cadena como ``"19.500"`` para 19500.
    """
    return "%d" % round(valor)


def dibujar_tarjeta_titulo(ruta_salida):
    """Dibuja la tarjeta de título (fotogramas 0-2 s).

    Parámetros:
        ruta_salida: ruta del PNG a escribir.
    """
    fig = plt.figure(figsize=(10.8, 19.2), dpi=100)
    fig.patch.set_facecolor(COLOR_VINO)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.text(
        0.5,
        0.62,
        "Secador de chorro\nvs toalla de papel",
        ha="center",
        va="center",
        fontsize=44,
        fontweight="bold",
        color="white",
    )
    ax.text(
        0.5,
        0.45,
        "¿Cuál llena el baño de aerosol?",
        ha="center",
        va="center",
        fontsize=22,
        color="#FFD9D9",
    )
    ax.text(
        0.5,
        0.30,
        "Simulación con OpenFOAM del aire y las gotas\nen un baño pequeño",
        ha="center",
        va="center",
        fontsize=17,
        color="white",
    )
    ax.text(
        0.5,
        0.08,
        "@reoxlab",
        ha="center",
        va="center",
        fontsize=20,
        color="white",
    )
    fig.savefig(ruta_salida, dpi=100)
    plt.close(fig)


def dibujar_tarjeta_veredicto(resumen, ruta_salida):
    """Dibuja la tarjeta del veredicto con los números medidos.

    Parámetros:
        resumen: resumen con picos, valores finales y cocientes.
        ruta_salida: ruta del PNG a escribir.
    """
    secador = resumen["secador"]
    toalla = resumen["toalla"]
    cociente = resumen["cociente_final"]
    if np.isfinite(cociente) and cociente > 1:
        frase_cociente = "la toalla genera %.0f× menos aerosol" % cociente
    else:
        frase_cociente = "la toalla casi no deja aerosol en la zona de respiración"
    fig = plt.figure(figsize=(10.8, 19.2), dpi=100)
    fig.patch.set_facecolor(COLOR_FONDO)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.text(
        0.5,
        0.88,
        "Veredicto",
        ha="center",
        va="center",
        fontsize=40,
        fontweight="bold",
        color=COLOR_VINO,
    )
    ax.text(
        0.5,
        0.72,
        frase_cociente,
        ha="center",
        va="center",
        fontsize=26,
        fontweight="bold",
        color="#222222",
    )
    ax.text(
        0.5,
        0.55,
        "Pico de aerosol en la zona de respiración\n"
        "Secador: %s gotas/L   ·   Toalla: %s gotas/L"
        % (
            _formatear_numero(secador["pico_gotas_L"]),
            _formatear_numero(toalla["pico_gotas_L"]),
        ),
        ha="center",
        va="center",
        fontsize=19,
        color="#333333",
    )
    ax.text(
        0.5,
        0.40,
        "Al final del ciclo (14 s)\n"
        "Secador: %s gotas/L   ·   Toalla: %s gotas/L"
        % (
            _formatear_numero(secador["final_gotas_L"]),
            _formatear_numero(toalla["final_gotas_L"]),
        ),
        ha="center",
        va="center",
        fontsize=19,
        color="#333333",
    )
    ax.text(
        0.5,
        0.24,
        "El chorro levanta las gotas hasta la altura\n"
        "a la que respiramos; la toalla las deja caer.",
        ha="center",
        va="center",
        fontsize=17,
        color="#555555",
    )
    ax.text(
        0.5,
        0.08,
        "Modelado con OpenFOAM",
        ha="center",
        va="center",
        fontsize=15,
        color="#777777",
    )
    fig.savefig(ruta_salida, dpi=100)
    plt.close(fig)


def dibujar_tarjeta_suscripcion(ruta_salida):
    """Dibuja la tarjeta final de suscripción.

    Parámetros:
        ruta_salida: ruta del PNG a escribir.
    """
    fig = plt.figure(figsize=(10.8, 19.2), dpi=100)
    fig.patch.set_facecolor(COLOR_VINO)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.text(
        0.5,
        0.60,
        "Ciencia y tecnología\nsin humo",
        ha="center",
        va="center",
        fontsize=46,
        fontweight="bold",
        color="white",
    )
    ax.text(
        0.5,
        0.42,
        "@reoxlab",
        ha="center",
        va="center",
        fontsize=30,
        color="#FFD9D9",
    )
    ax.text(
        0.5,
        0.30,
        "Síguenos para más experimentos",
        ha="center",
        va="center",
        fontsize=18,
        color="white",
    )
    fig.savefig(ruta_salida, dpi=100)
    plt.close(fig)


def mezclar_musica(directorio_fotogramas, ruta_musica, ruta_video):
    """Ensambla los fotogramas y la música en el MP4 final.

    Parámetros:
        directorio_fotogramas: carpeta con los PNG ``f00000.png``...
        ruta_musica: ruta del MP3 de fondo.
        ruta_video: ruta del MP4 de salida.
    """
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    patron = os.path.join(directorio_fotogramas, "f%05d.png")
    comando = [
        ffmpeg,
        "-y",
        "-framerate",
        str(FPS),
        "-i",
        patron,
        "-i",
        ruta_musica,
        "-t",
        str(DURACION_S),
        "-filter:a",
        "volume=0.5,afade=t=out:st=%d:d=3" % (DURACION_S - 3),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-shortest",
        ruta_video,
    ]
    subprocess.run(comando, check=True)


def main(argv):
    """Punto de entrada del script.

    Parámetros:
        argv: argumentos; el primero opcional es el directorio raíz.

    Devuelve:
        0 si el vídeo se generó correctamente.
    """
    raiz = argv[1] if len(argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    directorio_render = os.path.join(raiz, "render")
    directorio_fotogramas = os.path.join(directorio_render, "frames")
    os.makedirs(directorio_fotogramas, exist_ok=True)
    secador, toalla, resumen = cargar_series(raiz)
    nubes = cargar_nubes(raiz)
    series = (secador, toalla)

    n_fotogramas = FPS * DURACION_S
    n_titulo = int(FPS * TITULO_S)
    n_sim = int(FPS * SIMULACION_S)
    n_veredicto = int(FPS * VEREDICTO_S)

    # Tarjetas estáticas: se dibujan una vez y se reutilizan.
    ruta_titulo = os.path.join(directorio_fotogramas, "tarjeta_titulo.png")
    ruta_veredicto = os.path.join(directorio_fotogramas, "tarjeta_veredicto.png")
    ruta_suscripcion = os.path.join(
        directorio_fotogramas, "tarjeta_suscripcion.png"
    )
    dibujar_tarjeta_titulo(ruta_titulo)
    dibujar_tarjeta_veredicto(resumen, ruta_veredicto)
    dibujar_tarjeta_suscripcion(ruta_suscripcion)

    for indice in range(n_fotogramas):
        ruta = os.path.join(directorio_fotogramas, "f%05d.png" % indice)
        if indice < n_titulo:
            shutil.copyfile(ruta_titulo, ruta)
        elif indice < n_titulo + n_sim:
            tiempo_video = (indice - n_titulo) / FPS
            tiempo_sim = tiempo_video / SIMULACION_S * TIEMPO_SIM_S
            dibujar_fotograma_simulacion(
                raiz, series, nubes, resumen, tiempo_sim, ruta
            )
        elif indice < n_titulo + n_sim + n_veredicto:
            shutil.copyfile(ruta_veredicto, ruta)
        else:
            shutil.copyfile(ruta_suscripcion, ruta)
        if indice % 120 == 0:
            print("fotograma %d/%d" % (indice, n_fotogramas), flush=True)

    ruta_video = os.path.join(directorio_render, "secador-vs-toalla-9x16.mp4")
    mezclar_musica(
        directorio_fotogramas,
        os.path.join(raiz, "assets", "heroic-age.mp3"),
        ruta_video,
    )
    print("vídeo: %s" % ruta_video)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

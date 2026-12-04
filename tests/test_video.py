"""Tests del vídeo final secador-vs-toalla.

Verifica el MP4 renderizado: existe, dura 30-45 s, es 1080×1920 a
24 fps y lleva pista de audio (la música de fondo). La información se
extrae de la salida de ``ffmpeg -i`` (binario de imageio-ffmpeg).
"""
import os
import re
import subprocess

import imageio_ffmpeg
import pytest

from conftest import RAIZ, SERIES, VIDEO

#: Duración aceptada del vídeo en segundos.
DURACION_MIN_S = 30.0
DURACION_MAX_S = 45.0
#: Dimensiones exigidas (vertical 9:16).
ANCHO_ESPERADO = 1080
ALTO_ESPERADO = 1920
#: Fotogramas por segundo exigidos.
FPS_ESPERADO = 24


def info_ffmpeg(ruta_video):
    """Devuelve la salida de ``ffmpeg -i`` de un vídeo.

    Parámetros:
        ruta_video: ruta del MP4 a inspeccionar.

    Devuelve:
        Texto combinado de stdout y stderr de ffmpeg.
    """
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    proceso = subprocess.run(
        [ffmpeg, "-i", ruta_video],
        capture_output=True,
        text=True,
        check=False,
    )
    return proceso.stdout + proceso.stderr


def test_video_existe_y_pesa():
    """El vídeo existe y no está vacío."""
    assert os.path.isfile(VIDEO), "no existe %s" % VIDEO
    assert os.path.getsize(VIDEO) > 100_000, "el vídeo pesa muy poco"


def test_series_necesarias_existen():
    """Existen las series y el resumen que alimentan el vídeo."""
    for nombre in ("secador.csv", "toalla.csv", "resumen.json"):
        ruta = os.path.join(SERIES, nombre)
        assert os.path.isfile(ruta), "falta %s" % ruta


def test_video_duracion_y_dimensiones():
    """El vídeo dura 30-45 s y es 1080×1920."""
    info = info_ffmpeg(VIDEO)
    coincidencia = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    assert coincidencia, "ffmpeg no muestra la duración:\n%s" % info
    horas, minutos, segundos = coincidencia.groups()
    duracion = int(horas) * 3600 + int(minutos) * 60 + float(segundos)
    assert DURACION_MIN_S <= duracion <= DURACION_MAX_S, (
        "duración %.1f s fuera de [%.0f, %.0f]" % (duracion, DURACION_MIN_S, DURACION_MAX_S)
    )
    assert "%dx%d" % (ANCHO_ESPERADO, ALTO_ESPERADO) in info, (
        "el vídeo no es 1080×1920:\n%s" % info
    )


def test_video_fps():
    """El vídeo va a 24 fps."""
    info = info_ffmpeg(VIDEO)
    assert "24 fps" in info, "el vídeo no va a 24 fps:\n%s" % info


def test_video_tiene_audio():
    """El vídeo lleva pista de audio (música de fondo)."""
    info = info_ffmpeg(VIDEO)
    assert re.search(r"Stream #\d+:\d+.*Audio", info), (
        "el vídeo no tiene pista de audio:\n%s" % info
    )


def test_video_tiene_video_h264():
    """La pista de vídeo es H.264."""
    info = info_ffmpeg(VIDEO)
    assert re.search(r"Stream #\d+:\d+.*Video: h264", info), (
        "la pista de vídeo no es H.264:\n%s" % info
    )

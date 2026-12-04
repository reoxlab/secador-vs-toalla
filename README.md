# Secador vs toalla

Versión Reox Lab del reel de AeroJAX CFD: secador de chorro frente a
toalla de papel en un baño pequeño. Se mide el aerosol en la zona de
respiración, en gotas por litro. **Modelado con OpenFOAM** (v14,
`denseParticleFoam`).

## Estado (2026-12-04)

**Posproceso terminado, calibración fuera de tolerancia, sin vídeo.**

- Corridas OpenFOAM 14 terminadas limpias en HAL (`secador` y `toalla`,
  14 s, malla de 7.680 celdas).
- Números medidos (`openfoam/series/resumen.json`): secador pico
  **37,5 gotas/L** (ref. 19.500), final **12,5** (ref. 16.500); toalla
  **0,0** (ref. 875 / 440). Cociente no medible (división por cero).
- Causa: el chorro descendente, sin manos que lo interrumpan, deposita
  el 96 % de las gotas en el suelo; el gas es laminar y no las vuelve a
  subir. Ver `docs/modelo.md` §6–§8.
- Tests: 4 passed, 7 failed. No se infló la escala ni se movieron las
  tolerancias: la discrepancia es del modelo, no del reel.
- Pendiente de autorización: re-simular (v0.2.0) con manos como
  obstáculo + inyección en las manos y/o malla más fina y turbulencia.

## Estructura

- `openfoam/generar_caso.py` — genera los dos casos (baño 2,0×1,6×2,4 m).
- `openfoam/correr_todo.sh` — corre ambas simulaciones.
- `openfoam/postprocesar.py` — series CSV + `resumen.json` + nubes NPZ.
- `openfoam/series/` — series medidas (CSV, NPZ, `resumen.json`).
- `render/renderizar_video.py` — vídeo 1080×1920, 36 s a 24 fps (pendiente).
- `tests/` — calibración contra el reel y propiedades del vídeo.
- `assets/heroic-age.mp3` — «Heroic Age» de Kevin MacLeod (CC-BY 3.0).

Los directorios de caso (`openfoam/secador/`, `openfoam/toalla/`) y los
VTK no se versionan: se regeneran con `generar_caso.py` + `correr_todo.sh`.

## Uso

```bash
python3 openfoam/generar_caso.py openfoam
bash openfoam/correr_todo.sh
python3 openfoam/postprocesar.py openfoam
python3 render/renderizar_video.py .
python3 -m pytest tests/ -q
```

Todo en español y en sistema métrico. Toda función comentada en español.

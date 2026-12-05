# Secador vs toalla

Versión Reox Lab del reel de AeroJAX CFD: secador de chorro frente a
toalla de papel en un baño pequeño. Se mide el aerosol en la zona de
respiración, en gotas por litro. **Modelado con OpenFOAM** (v14,
`denseParticleFoam`).

## Estado (2026-12-04)

**v0.4.0 terminada: fuera de tolerancia, SIN vídeo.** Secador pico
**65,6 gotas/L** a 6,50 s, final 21,9; toalla 0,0. El cambio de ángulo
empeoró el resultado 5,2× respecto a v0.3.0 (343,8 / 93,8): la
hipótesis queda refutada. Ver `docs/modelo.md` §13–§14.

**v0.3.0 terminada: fuera de tolerancia, SIN vídeo.** Secador pico
**343,8 gotas/L** a 10,00 s, final 93,8; toalla 0,0. El chorro a
velocidad real empeoró la calibración (v0.2.0: 815,6): la
recirculación barre la zona a 4,8 m/s y las gotas no se acumulan.
Ver `docs/modelo.md` §11–§12.

- v0.1.0: secador pico 37,5 gotas/L, final 12,5; toalla 0,0. El chorro
  descendente, sin manos, depositaba el 96 % de las gotas en el suelo.
  Ver `docs/modelo.md` §6–§8.
- v0.2.0: manos como obstáculo + malla 0,05 m + k-ω SST. Secador pico
  **815,6 gotas/L** a 13,5 s, final 634,4; toalla 0,0. Mejora 21,7×
  pero 12× por debajo del mínimo de tolerancia (9.750): fuera de
  tolerancia, sin vídeo. Ver `docs/modelo.md` §7.1 y §10.
- v0.3.0 (autorizada 2026-12-04 08:14 CST): chorro a **120 m/s**
  (velocidad real), malla **100.152 celdas** (0,025 m en el penacho),
  Courant máximo 3,0 (validado por piloto), 6 subdominios en HAL,
  ~2,4 h de corrida. Mismo total de agua (0,65 mL por secado): no se
  infla `nParticle` ni se mueven las tolerancias. Resultado: pico
  343,8 gotas/L a 10,00 s, final 93,8; 28× por debajo del mínimo de
  tolerancia (9.750). Causa raíz: la zona es una región de tránsito
  (|U| media 4,75 m/s, U_z −2,67 m/s), tiempo de residencia ~0,1 s.
  Se corrigió un error de orden de instantes en el NPZ de
  `postprocesar.py` (ver `docs/modelo.md` §12).
  Ver `docs/modelo.md` §11–§12.
- v0.4.0 (autorizada 2026-12-04 14:40 CST): chorro a **40°** (pilotos,
  docs/modelo.md §13), misma velocidad (120 m/s), malla e inyección.
  Corrida completa en HAL (secador ~2,4 h + toalla ~16 min): pico
  65,6 / final 21,9 gotas/L, toalla 0,0 — fuera de tolerancia, sin
  vídeo; tests 10 passed / 7 failed (docs/modelo.md §14).
- Tests: 10 passed, 7 failed (v0.4.0). Pasan las 5 guardas del modelo
  (`tests/test_modelo.py`: chorro > 100 m/s, agua 0,654 mL, malla
  100.152 celdas, toalla sin chorro, alineación del NPZ) y 4 de
  calibración/vídeo. Fallan, como corresponde al veredicto, el pico
  del secador (343,8 fuera de [9.750, 39.000]), los valores finales
  (93,8 < 1.650) y los 5 de vídeo (no hay vídeo).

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

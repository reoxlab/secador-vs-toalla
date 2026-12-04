# Secador vs toalla — modelo

Versión Reox Lab del reel de AeroJAX CFD («Hand-dryer vs paper-towel»):
un secador de chorro frente a una toalla de papel en un baño pequeño.
Se mide el aerosol en la zona de respiración, en gotas por litro.

> **Estado (2026-12-04 03:00 CST): v0.2.0 medida y TAMBIÉN FUERA de
> tolerancia (§7, §10). El penacho sube (el mecanismo funciona) pero
> la zona recibe solo ~1,3 % de las gotas: pico 815,6 gotas/L frente
> a 19.500 del reel. NO HAY VÍDEO: sin veredicto válido no hay vídeo
> que entregar. La v0.1.0 está en `openfoam/secador-v010/`,
> `openfoam/toalla-v010/` y `openfoam/series-v010/`.**

## 1. El original (AeroJAX CFD)

- Baño pequeño, dos figuras frente a los aparatos. Gráfica en vivo de
  aerosol en la zona de respiración (gotas por litro) de 0 a 14 s.
- Pico: secador ~19.500 gotas/L, toalla ~850–900 (~20–22×).
- Al final del ciclo: 16.500 vs 440 gotas/L (~37×; el pie dice 35×).
- «Simulated with AeroJAX», 3D, lattice Boltzmann.

## 2. Modelo Reox Lab (OpenFOAM 14)

- **Modelado con OpenFOAM** (solver `incompressibleDenseParticleFluid`,
  módulo `denseParticleFoam`, nube lagrangiana MPPIC).
- Baño reducido de 2,0 m (x) × 1,6 m (y) × 2,4 m (z), un solo bloque
  por tramo, malla gruesa de 0,1 m (**7.680 celdas**, `checkMesh` OK).
  El dispositivo está en la pared x = 0: parche `chorro`
  (0,30 m × 0,12 m, a 1,10 m de altura) y rejilla `salida` en la pared
  opuesta. Todo lo demás son paredes.
- **Gas laminar** (`simulationType laminar`, sin modelo de turbulencia).
- Tiempo simulado 14 s (10 s de inyección + 4 s de cola), escritura
  cada 0,5 s (29 instantes), Courant máximo 0,5.
- Gotas de agua (ρ = 1.000 kg/m³), distribución normal de diámetros
  10–100 µm, media 50 µm, σ 15 µm, con gravedad.

## 3. Casos (parámetros AJUSTADOS, no medidos)

| | Secador | Toalla |
|---|---:|---:|
| Chorro de aire (m/s) | (18, 0, −12) | (0,2, 0, −0,2) |
| Velocidad de inyección (m/s) | (18, 0, −12) | (0,1, 0, −0,4) |
| Parcelas por segundo | 2.000 | 400 |
| Gotas por parcela (`nParticle`) | 500 | 50 |
| Gotas inyectadas por segundo | 1.000.000 | 20.000 |
| Duración de la inyección (s) | 10 | 10 |

El módulo del chorro (~21,6 m/s) es AJUSTADO: los secadores reales
superan los 100 m/s en boquilla, pero con malla de 0,1 m eso exigiría
un dt diminuto; el chorro sigue dominando el flujo del baño.

## 4. Medición

Zona de respiración (caja donde respira la persona frente al aparato):
x 0,5–1,3 m, y 0,55–1,05 m, z 1,4–1,8 m. Volumen 0,16 m³ = 160 L.
La concentración es la suma de `nParticle` de las parcelas dentro de
la caja dividida por 160 L. `openfoam/postprocesar.py` convierte cada
instante con `foamToVTK -ascii` y lee las nubes lagrangianas.

> Nota técnica: en OpenFOAM 14 `foamToVTK` escribe las nubes en plano
> (`VTK/lagrangian/cloud/cloud_N.vtk`), sin subdirectorio por instante.
> El instante de cada archivo se lee del `log.foamToVTK` (cada bloque
> `Time: <t>` va seguido de su línea `Lagrangian:`); ver
> `tiempos_de_nube()` en `postprocesar.py`.

## 5. Números medidos (series en `openfoam/series/`)

| | Pico (gotas/L) | Final a 14 s (gotas/L) |
|---|---:|---:|
| Secador (medido) | **37,5** a 1,5 s | **12,5** |
| Secador (reel) | 19.500 | 16.500 |
| Toalla (medida) | **0,0** | **0,0** |
| Toalla (reel) | 875 | 440 |
| Cociente (medido) | ∞ (división por cero) | ∞ |
| Cociente (reel) | ~22× | ~37× |

Tests: 4 passed, 7 failed (`pytest tests/ -q`). Fallan
`test_pico_secador_en_factor_dos` (37,5 fuera de [9.750, 39.000]),
`test_valores_finales_con_sentido` (final del secador 12,5 < 1.650) y
los 5 de `test_video.py` (no hay vídeo renderizado).

## 6. Diagnóstico de la causa raíz (medido, no supuesto)

- **El aire sí se mueve**: en el último instante, |U| media 2,48 m/s
  en el baño y 2,26 m/s en la zona de respiración (máx. 19,1 m/s en el
  chorro); el 38,8 % de las celdas tiene U_z > 0,5 m/s. Hay
  recirculación.
- **Pero en la zona de respiración el aire baja**: U_z media −1,01 m/s
  (descendente). El aire que pasa por la zona viene de arriba, limpio.
- **Las gotas se depositan en el suelo**: a 6 s, el 96,5 % de las gotas
  del secador está por debajo de 0,5 m (centro de masa z = 0,05 m,
  x = 1,44 m, pegadas a la pared opuesta); solo ~0,4 % llega a
  1,4–1,8 m. A 14 s sigue el 93,4 % en el suelo.
- **La toalla no levanta nada**: sus gotas caen junto a la pared
  (centro de masa x ≈ 0,13 m, z ≈ 0,5–0,8 m) y ninguna llega a 1,4 m.

En resumen: el chorro descendente, sin manos que lo interrumpan, lanza
las gotas contra el suelo, donde quedan depositadas (el modelo de pared
no las resuspende), y el gas es laminar (sin mezcla turbulenta que las
vuelva a subir). La zona de respiración recibe solo ~0,1 % de las
gotas inyectadas. El modelo reducido no reproduce el fenómeno del reel,
donde las manos y el rebote forman un penacho que sube hasta la cara.

## 7. Discrepancia con el reel

El pico medido del secador (37,5 gotas/L) está **520× por debajo** de
la referencia (19.500). No es un error de conteo (la serie usa todas
las parcelas del VTK, no la muestra de 6.000 del render) ni de escala:
para llegar a 19.500 gotas/L en la zona haría falta que ~30 % de las
gotas inyectadas pasara por ella, cuando solo pasa ~0,1 %. Inflar el
peso estadístico (`nParticle`) en 500–1.000× para forzar el número
sería falsear el resultado: implicaría ~10¹⁰ gotas por secado, sin
sentido físico. **No se hizo.**

### 7.1 Discrepancia v0.2.0 (medida 2026-12-04 03:00 CST)

La re-simulación con manos + malla 0,05 m + k-ω SST + inyección en
las manos (§8) mejora el pico **21,7×** (37,5 → **815,6 gotas/L** a
13,5 s; final **634,4** a 14 s), pero sigue **fuera de tolerancia**:
el pico está 12× por debajo del mínimo aceptado (9.750) y el final
2,6× por debajo de 1.650. La toalla sigue en 0,0. **No se renderiza
vídeo ni se falsea el veredicto.**

Causa raíz medida (secador, series en `openfoam/series/`):

- **El penacho SÍ sube ahora**: en el último instante, U_z media en
  la zona de respiración es **+0,37 m/s** (ascendente; en v0.1.0 era
  −1,01 m/s), |U| media 1,19 m/s, 34,4 % de las celdas con
  U_z > 0,5 m/s. El chorro choca con las manos y se desvía arriba.
- **Las gotas ya no se van todas al suelo**: a 14 s solo el 46,5 %
  está por debajo de 0,5 m (v0.1.0: 93,4 %); el centro de masa subió
  de z = 0,05 m a **z = 0,77 m**; quedan 14.317 parcelas en el aire
  (de 20.000 inyectadas).
- **Pero el penacho se diluye en todo el baño**: la zona recibe solo
  **~1,3 %** de las gotas en el aire (v0.1.0: ~0,1 %). La zona es
  160 L de 7.680 L (2 % del baño): la concentración en la zona está
  ya cerca del promedio del baño, no 30× concentrada como exige el
  reel. El penacho del modelo reducido es una recirculación ancha,
  no la columna estrecha que en el reel llega directa a la cara.
- **La serie sube durante todo el ciclo** (3,1 a 1,5 s → 815,6 a
  13,5 s): la zona se va llenando despacio y no hay pico temprano;
  el modelo no concentra, acumula.
- **La toalla no mueve nada**: sus gotas (cono de 0,5 m/s sobre las
  manos) caen 0,05 m y quedan rebotando sobre las manos
  (centro de masa fijo en (0,21, 0,80, 0,90) m de 3 s a 14 s);
  ninguna llega a la zona. Eso es coherente con una toalla — pero
  el reel le atribuye 875 gotas/L, que en este modelo reducido no
  aparecen (fondo ambiental no resuelto).

Para llegar a 9.750 gotas/L con este mecanismo haría falta 12× más
gotas inyectadas (1,2×10⁸ por secado ≈ 7,8 mL de agua en gotas de
50 µm), muy por encima de la película de agua de unas manos mojadas
(~1 mL). **No se hizo.** Cerrar la brecha exigiría otro cambio de
modelo fuera de este alcance (chorro a velocidad real >100 m/s,
malla fina local en el penacho, o columna concentrada), que necesita
autorización expresa nueva.

## 8. Modelo v0.2.0 (autorizado 2026-12-04 00:54 CST)

Re-simulación autorizada por Francisco con alcance exacto: manos como
obstáculo + inyección en la zona de las manos con dispersión, y malla
más fina con turbulencia k-ω SST. Cambios respecto a la v0.1.0
(§2–§3), todos en `openfoam/generar_caso.py`:

- **Manos como bloque sólido** bajo la boca del aparato: caja
  x 0–0,35 m, y 0,65–0,95 m, z 0,80–0,90 m (parche `manos`, pared con
  `noSlip` y rebote de gotas e = 0,2). El chorro ya no llega al suelo:
  choca con las manos y se desvía hacia arriba y hacia los lados.
- **Malla de 0,05 m** (40 × 32 × 48 − bloque de las manos =
  **61.356 celdas**): las manos quedan con 2 celdas de espesor y la
  boca con 2–3 celdas, para resolver el desvío del chorro.
- **Turbulencia k-ω SST** (`simulationType RAS`, `kOmegaSST`) con
  funciones de pared (`kqRWallFunction`, `omegaWallFunction`,
  `nutkWallFunction`) y valores de entrada AJUSTADOS de intensidad
  turbulenta 5 % (secador: k = 1,75 m²/s², ω = 200 1/s; toalla:
  k ≈ 3×10⁻⁴ m²/s², ω ≈ 2,6 1/s). La mezcla turbulenta mantiene las
  gotas de 50 µm en suspensión en vez de dejarlas caer al suelo.
- **Dispersión estocástica de parcelas** (`stochasticDispersionRAS`,
  ligada al campo k del SST).
- **Inyección repartida (secador)**: la mitad de las gotas sigue
  naciendo en el chorro (`patchInjection`, 1.000 parcelas/s × 500
  gotas) y la otra mitad nace **en la zona de las manos**
  (`coneInjection` en (0,18, 0,80, 0,95) m, dirección (0,5, 0, 1),
  |U| = 3 m/s, cono de 35°, 1.000 parcelas/s × 500 gotas): son las
  gotas arrancadas de las manos por el rebote del chorro, que el
  penacho ascendente lleva a la zona de respiración. **El total
  inyectado no cambia**: 1.000.000 gotas/s × 10 s = 10⁷ gotas por
  secado, ~0,65 mL de agua en gotas de 50 µm, físicamente sensato
  (la película de agua de unas manos mojadas es del orden de 1 mL).
- **Inyección en las manos (toalla)**: sin chorro de aire, sus gotas
  salen de las manos que se frotan (`coneInjection` en el mismo
  punto, dirección (0,3, 0, 1), |U| = 0,5 m/s, cono de 45°,
  400 parcelas/s × 50 gotas = 20.000 gotas/s, igual que en v0.1.0).
- **Corrida en paralelo** (4 subdominios scotch, núcleos 8–11 de HAL
  con `nice -n 19`, sin estorbar a DistroRL Lote 5 ni al demo
  JAX-FEM), con `reconstructPar` antes del posproceso.

| | Secador v0.2.0 | Toalla v0.2.0 |
|---|---:|---:|
| Chorro de aire (m/s) | (18, 0, −12) | (0,2, 0, −0,2) |
| Inyección en chorro | 1.000 parc/s × 500 | — |
| Inyección cónica en manos | 1.000 parc/s × 500, \|U\| 3 m/s, cono 35° | 400 parc/s × 50, \|U\| 0,5 m/s, cono 45° |
| Gotas inyectadas por segundo | 1.000.000 | 20.000 |
| Malla / turbulencia | 0,05 m, 61.356 celdas, k-ω SST | igual |

Mecanismo esperado: el chorro choca con las manos, el aire desviado
y la dispersión turbulenta forman el penacho ascendente, y las gotas
inyectadas sobre las manos suben con él hasta la zona de respiración
(z 1,4–1,8 m). La calibración se juzga con la misma tolerancia:
pico del secador en [9.750, 39.000] gotas/L y final > 1.650.

**Corrida v0.2.0 (HAL, 2026-12-04 01:10–02:59 CST)**: secador
exit=0, `End` a 14,000231 s, ExecutionTime 4.912 s / ClockTime
5.730 s, 29 instantes, reconstruct exit=0; toalla exit=0, `End` a
13,999799 s, reconstruct exit=0. Ambas en paralelo (4 rangos,
núcleos 8–11, `nice -n 19`). Tres errores de diccionario corregidos
en el arranque (`uniformParcelSize nParticle` en el cono,
`wallDist meshWave` para el SST, `phi phi.air` en los `inletOutlet`
de k/ω).

## 9. Vídeo (pendiente)

Estructura prevista (36 s a 24 fps, 1080×1920): tarjeta de título
(0–2 s), simulación a mitad de velocidad (2–28 s, tres franjas como el
original: gráfica arriba, vistas laterales en medio, vistas en planta
abajo), veredicto con los números medidos (28–32 s) y tarjeta de
suscripción (32–36 s, lema «Ciencia y tecnología sin humo», @reoxlab).
Música: «Heroic Age» de Kevin MacLeod (CC-BY 3.0), en
`assets/heroic-age.mp3`. **No renderizado**: sin veredicto válido no
hay vídeo que entregar. El render ya dibuja las manos en la vista
lateral y dice «malla de 0,05 m» en el crédito, listo para cuando
haya números dentro de tolerancia.

## 10. Números medidos v0.2.0 (series en `openfoam/series/`)

| | Pico (gotas/L) | Final a 14 s (gotas/L) |
|---|---:|---:|
| Secador (medido) | **815,6** a 13,5 s | **634,4** |
| Secador (reel) | 19.500 | 16.500 |
| Toalla (medida) | **0,0** | **0,0** |
| Toalla (reel) | 875 | 440 |
| Cociente (medido) | ∞ (división por cero) | ∞ |
| Cociente (reel) | ~22× | ~37× |

Tests (`pytest tests/ -q`): 4 passed, 7 failed — igual que en v0.1.0.
Siguen fallando `test_pico_secador_en_factor_dos` (815,6 fuera de
[9.750, 39.000]) y `test_valores_finales_con_sentido` (final del
secador 634,4 < 1.650), y los 5 de `test_video.py` (no hay vídeo).
Pasan `test_series_cubren_el_ciclo_completo`,
`test_pico_toalla_no_supera_el_orden_de_magnitud`,
`test_cociente_final_al_menos_diez` y
`test_series_necesarias_existen`.

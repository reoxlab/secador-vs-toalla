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

## 11. Modelo v0.3.0 (autorizado 2026-12-04 08:14 CST)

Cambio de modelo mayor autorizado por Francisco con alcance exacto:
chorro a VELOCIDAD REAL con malla fina local en el penacho. Cambios
respecto a la v0.2.0 (§8), todos en `openfoam/generar_caso.py`:

- **Chorro a 120 m/s** (antes 21,6 m/s): velocidad real en boquilla
  de un secador de alta velocidad (los aparatos reales dan 100–
  200 m/s; p. ej. Dyson Airblade ~190 m/s). Misma dirección que en
  v0.2.0 (34° bajo la horizontal, (100, 0, −67) m/s): cambia la
  velocidad, no la geometría. Las gotas del chorro nacen con esa
  velocidad. El flujo de cantidad de movimiento del chorro es
  (120/21,6)² ≈ 31× el de v0.2.0.
- **Malla fina local en el penacho** (antes 0,05 m uniforme):
  base de 0,05 m con refinamiento a **0,025 m** en la banda central
  en y (0,65–0,95 m, 12 celdas) y en los tramos en z 0,90–1,10 m
  (8 celdas) y 1,22–1,80 m (23 celdas, hasta la zona de respiración),
  incluida la boca (1,10–1,22 m, 5 celdas de 0,024 m). blockMesh es
  conforme, así que el refinamiento se hace con tramos completos que
  se extienden por todo el baño en esa franja. **100.152 celdas**
  (checkMesh OK, no ortogonalidad 0, alargamiento máx. 2,08).
  La boca queda con 60 caras (12 × 5).
- **Courant máximo 3,0** (antes 0,5): con el chorro a 120 m/s,
  Co 0,5 daría dt ~1e-4 s y ~140.000 pasos (~16 h en HAL); Co 1,0
  daría dt 1,8e-4 s y ~76.000 pasos (~7 h). PIMPLE es implícito y
  admite Co > 1; el dt resultante (5,6e-4 s) resuelve las escalas
  del flujo (tránsito del penacho ~0,1–0,5 s; renovación del baño
  ~2 s) con ~1.000 pasos por escala, y las gotas se mueven menos de
  una celda por paso en el penacho (30 m/s × 5,6e-4 s = 1,7 cm).
  **Validado por piloto** (abajo): el campo de gas a Co 3,0
  coincide con el de Co 1,0 a 0,5 s dentro del 5 %.
- **6 subdominios** (antes 4) en los 6 núcleos físicos de HAL
  (0–5, sin hiperhilos: MPI solo ve 6 huecos en 0–7 y con 8 rangos
  daba error de asignación). El coordinador de ventilador-ventana
  ocupa los núcleos 8–11; la corrida va con `nice -n 19`.
- **Sin cambios en el agua ni en la inyección**: el total inyectado
  sigue siendo 10⁶ gotas/s × 10 s = 10⁷ gotas ≈ 0,65 mL por secado
  (chorro 1.000 parc/s × 500 + cono en manos 1.000 parc/s × 500,
  Umag 3 m/s, cono 35°); la toalla sigue en 20.000 gotas/s. No se
  infla `nParticle` ni se mueven las tolerancias. La v0.2.0 está
  preservada en `openfoam/secador-v020/`, `openfoam/toalla-v020/` y
  `openfoam/series-v020/` (ignorados por git).

### 11.1 Pilotos (HAL, 2026-12-04 08:25–09:05 CST)

Antes de la corrida completa se hicieron dos pilotos del secador
(2,0 s simulados) para medir el coste y validar el paso de tiempo:

- **Piloto Co 1,0** (hasta 0,5 s; detenido a propósito): dt
  1,85e-4 s, ~0,33–0,76 s/paso. A 0,5 s: 1 parcela en la zona
  (**3,1 gotas/L**); gas en la zona |U| media 6,51 m/s, U_z media
  **−4,49 m/s** (descendente), U_x −3,40 m/s; encima de las manos
  |U| media 62,37 m/s (máx. 110,18 m/s: el chorro es real).
- **Piloto Co 3,0** (hasta 2,0 s, terminado limpio): dt 5,57e-4 s,
  ~0,33–0,43 s/paso. Gotas en la zona: 6,2 gotas/L a 0,5 s, 21,9 a
  1,0 s, 46,9 a 1,5 s y **75,0 a 2,0 s** (crece ~56 gotas/L/s a
  2 s). Gas en la zona: a 0,5 s |U| 6,68 m/s, U_z −4,75 m/s;
  a 1,0 s U_z −0,33 m/s; **a 1,5 s U_z +2,43 m/s (ascendente)**;
  a 2,0 s |U| 3,67 m/s, U_z −0,22 m/s, U_x −3,21 m/s.

**Validación de Co 3,0**: a 0,5 s el gas en la zona coincide entre
Co 1,0 y Co 3,0 dentro del 5 % (|U| 6,51 vs 6,68 m/s; U_z −4,49 vs
−4,75 m/s; U_x −3,40 vs −3,58 m/s) y las gotas están en el mismo
orden (3,1 vs 6,2 gotas/L, 1 vs 2 parcelas: ruido estadístico a
estos conteos tan bajos). Co 3,0 es válido para la corrida completa.

**Lo que dicen los pilotos sobre el mecanismo**: el chorro real
llena la zona ~8× más rápido que v0.2.0 a 2 s (75,0 vs 9,4
gotas/L), pero el flujo en la zona es rápido (|U| 3,7–7,3 m/s) y
oscila (U_z −4,75 → −0,33 → +2,43 → −0,22 m/s entre 0,5 y 2,0 s):
la zona es una región de tránsito de la gran recirculación (el
chorro pasa por encima de las manos, baja hasta el suelo a x≈1,7 m
y vuelve por el techo), no un penacho ascendente estable. La
extrapolación lineal del crecimiento a 2 s (~56 gotas/L/s) da
~750 gotas/L a 14 s, del orden de v0.2.0 (815,6) y 13× por debajo
del mínimo de tolerancia (9.750). El veredicto lo da la corrida
completa (§12); el piloto no basta para cerrar el caso.

**Columna concentrada (decisión)**: NO se aplica. Con el gas a
60 m/s sobre las manos, las gotas siguen al gas: el cono solo fija
las condiciones iniciales y su alcance balístico es ~0,12 m
(3 m/s × 7,7 ms), así que estrecharlo o acelerarlo no cambia a
dónde van las gotas. La columna solo serviría si el gas llevara un
penacho concentrado a la zona, y el piloto muestra que no lo hace.
Cambiar el ángulo del chorro para que choque de lleno con las
manos sería un cambio de geometría fuera del alcance autorizado
para v0.3.0; queda como propuesta para una versión posterior si
Francisco lo autoriza.

## 12. v0.3.0 — corrida completa y veredicto (2026-12-04)

Corrida completa en HAL, 6 subdominios en los núcleos físicos 0–5,
`nice -n 19` (los núcleos 8–11 los ocupaba el coordinador de
ventilador-ventana, que terminó por su cuenta sin interferencias).
Secador: 25.161 pasos, 14,000209 s simulados, ExecutionTime 8.494,8 s
(~2,4 h). Toalla: 2.804 pasos, 13,999799 s, ExecutionTime 932,2 s
(~16 min). Las cuatro salidas en `corridas.log` son `exit=0`
(secador, reconstrucción del secador, toalla, reconstrucción de la
toalla) y existe `CORRIDAS_TERMINADAS`.

### Números medidos

| Caso | Pico (gotas/L) | Tiempo del pico | Final a 14 s (gotas/L) |
|---|---|---|---|
| Secador | **343,8** | 10,00 s | **93,8** |
| Toalla | 0,0 | — | 0,0 |

Tolerancia del pico: [9.750, 39.000] gotas/L. **Veredicto: fuera de
tolerancia, SIN vídeo.** El pico está 28× por debajo del mínimo
(9.750 / 343,8 = 28,4) y 57× por debajo del reel (19.500).

Comparación con v0.2.0: el pico es 2,37× **menor** (815,6 → 343,8) y
el final 6,77× menor (634,4 → 93,8). **El chorro a velocidad real
empeoró la calibración, no la mejoró.** La toalla sigue en 0,0, como
en v0.1.0 y v0.2.0.

La serie del secador (29 instantes, cada 0,5 s) no crece de forma
monótona: oscila con periodo de ~1–2 s (75,0 → 65,6 → 109,4 → 156,3 →
168,8 → 121,9 → 231,3 → 331,3 → 159,4 → 168,8 → 240,6 → 253,1 →
268,8 → 159,4 → 259,4 → 250,0 → **343,8** → 275,0 → 209,4 → 193,8 →
221,9 → 190,6 → 218,8 → 159,4 → 93,8 gotas/L). El pico cae justo al
final de la inyección (10 s) y después decae. La extrapolación lineal
del piloto (~56 gotas/L/s a 2 s → ~750 gotas/L a 14 s) era errónea:
el crecimiento se satura (la zona llega a un cuasi-estacionario donde
entra lo mismo que sale) y decae cuando cesa la inyección.

### Causa raíz medida

El chorro real mueve mucho más aire por la zona de respiración, y
eso la vacía en lugar de llenarla:

- Gas en la zona a 10 s (pico): |U| media **4,75 m/s** (máx. 9,15),
  U_z media **−2,67 m/s** (descendente), U_x +0,74 m/s. A 14 s:
  |U| 4,84 m/s, U_z −2,72 m/s. En v0.2.0 la zona tenía |U| media
  1,22 m/s y U_z +0,37 m/s (ascendente).
- Corredor del penacho a 10 s: |U| media 18,86 m/s (máx. 125,68),
  U_z −9,73 m/s, U_x +11,48 m/s. Encima de las manos: |U| media
  62,77 m/s (máx. 110,26), U_z −27,88 m/s, U_x +40,35 m/s: el chorro
  pasa por encima de las manos y baja en diagonal hacia el suelo.
- Tiempo de residencia en la zona: ~0,5 m / 4,8 m/s ≈ **0,1 s**
  (v0.2.0: ~0,4 s). La zona es una región de tránsito de la gran
  recirculación, no un penacho que se acumule.
- Centro de masa de las gotas (ponderado por nParticle): z = 0,84 m
  a 2 s, 1,02 m a 10 s, 1,04 m a 14 s. El chorro SÍ levanta las gotas
  más que en v0.2.0 (0,77 m), pero las reparte por todo el cuarto:
  en el pico la zona guarda 55.000 gotas, el **0,55 %** de las 10⁷
  inyectadas (v0.2.0: 1,3 %).

El mecanismo es inverso al esperado: más velocidad de chorro →
recirculación más rápida por la zona → menor tiempo de residencia →
menor concentración. Cerrar la brecha hasta 9.750 gotas/L exigiría
28× más gotas en la zona, es decir ~18 mL por secado, imposible con
la película de agua de unas manos (~1 mL). El modelo, tal como está
planteado (misma geometría, mismo total de agua), no puede reproducir
el reel: el aerosol del reel no cabe en 1 mL con esta geometría.

### Comprobaciones

- El valor a 2,0 s (75,0 gotas/L) coincide exactamente con el del
  piloto Co 3,0 medido con la herramienta de diagnóstico (§11).
- El postprocesado se corrió dos veces (la segunda tras corregir el
  orden de los instantes en el NPZ, ver abajo) y dio los mismos
  números: pico 343,8 a 10,00 s, final 93,8.
- **Error corregido en `postprocesar.py`**: las claves `p<i>`/`n<i>`
  del NPZ se numeraban en el orden de `glob` (lexicográfico), no en
  el cronológico (`cloud_17972.vtk` va antes que `cloud_1798.vtk`),
  mientras que `tiempos` sí se ordenaba. El render leía `p<i>` con
  `tiempos[i]` y habría dibujado la nube en instantes equivocados.
  Se ordenan los archivos por tiempo simulado antes del bucle y se
  regeneró el NPZ; verificación: a 10 s el NPZ escalado da 59.020
  gotas en zona frente a 55.000 del CSV (107 %, ruido de submuestra)
  y a 14 s da 15.000 exactas (100 %, sin submuestra). El CSV y
  `resumen.json` no se vieron afectados (se calculan directamente
  de los VTK, ordenados por tiempo).

### Propuestas para una versión posterior (sin autorizar)

Cambiar el ángulo del chorro para que choque de lleno con las manos
(cambio de geometría, fuera del alcance de v0.3.0) o reducir la
recirculación que barre la zona. Cualquiera de las dos es un cambio
de modelo mayor y queda pendiente de la decisión de Francisco.

## 13. Modelo v0.4.0 (autorizado 2026-12-04 14:40 CST)

Cambio de modelo autorizado por Francisco con alcance exacto: cambiar
el ÁNGULO del chorro (la alternativa no elegida era reducir la
recirculación). Cambios respecto a la v0.3.0 (§11), todos en
`openfoam/generar_caso.py`:

- **Chorro a 40° bajo la horizontal** (antes 34°): mismo módulo, 120 m/s
  (vector (91,93, 0, −77,13) m/s). La dirección se parametriza con
  `ANGULO_CHORRO_GRADOS` y `vector_chorro()`; los pilotos usan
  `--angulo` y `--tiempo-final`.
- Sin cambios en la malla (100.152 celdas), la inyección, el agua
  (0,654 mL), el Co 3,0 ni los 6 subdominios.

### 13.1 Por qué 40°: geometría y pilotos

Geometría: la boca está en x = 0, z 1,10–1,22 m (centro z = 1,16 m) y
las manos en x 0–0,35 m, z 0,80–0,90 m. El eje del chorro llega a
z = 0,90 m en x = 0,26 / tan(θ): a 34° cae en x = 0,39 m (fuera de
las manos, por eso v0.3.0 pasaba por encima); a 40° en x = 0,31 m
(cerca del borde delantero); a 45° en 0,26 m; a 55° en 0,18 m
(centro); a 65° en 0,12 m. El umbral para tocar las manos es 36,6°.

Pilotos (HAL, 2026-12-04 ~14:47–16:20 CST): solo el secador, 2,0 s
simulados, Co 3,0, 6 subdominios, diagnosticados con
`openfoam/diagnostico_piloto.py` (gas y gotas en la zona a 2 s;
herramienta validada contra v0.3.0: a 14 s reproduce |U| 4,84 m/s,
U_z −2,72 m/s y 93,75 gotas/L exactos):

| Ángulo | Gotas/L a 2 s | COM z gotas | Frac. z>1,4 m | U_z media zona | U_z en zona (x=0,9 m, 1,4–1,8 m) |
|---|---|---|---|---|---|
| 34° (v0.3.0) | 75,0 | 0,84 m | — | −0,22 m/s | — |
| 40° | 12,5 | 1,31 m | 0,504 | +0,45 m/s | +2,73 m/s |
| 45° | 21,9 | 1,28 m | 0,470 | −0,63 m/s | +1,12 m/s |
| 55° | 12,5 | 1,18 m | 0,420 | −2,15 m/s | −1,31 m/s |
| 65° | 28,1 | 1,24 m | 0,462 | −1,68 m/s | −1,21 m/s |

Lectura: los conteos de gotas en zona a 2 s son ruido (4–9 parcelas;
una parcela son 3,125 gotas/L) y NO discriminan; la decisión se apoya
en el campo de gas (4.096 celdas en la zona) y en la distribución de
las gotas (miles de parcelas: centro de masa y fracciones). El ángulo
empinado (55°) no crea el penacho ascendente esperado: el retorno
desciende por la zona (−2,15 m/s). El ángulo suave (40°) es el único
con U_z ascendente en la zona y el que más gotas levanta (COM z 1,31 m,
50 % por encima de 1,4 m). El mecanismo que llena la zona es la rama
ascendente del retorno (a x = 0,9 m el aire sube a +5 m/s por debajo
de z = 1,2 m en todos los ángulos); a 40° esa rama llega hasta dentro
de la zona, a 55°/65° se dobla por debajo de ella.

Caveat (aprendido de v0.3.0 §11.1): el piloto a 2 s no predice el pico
a 14 s; el veredicto lo da la corrida completa (§14).

## 14. Corrida completa v0.4.0 (2026-12-04 ~16:20–19:10 CST, HAL)

Secador ~2,4 h + toalla ~16 min, 6 subdominios, núcleos 0–5,
`nice -n 19`, Co máx 3,0, 14 s simulados, 29 instantes. Casos
preservados de v0.3.0 en `secador-v030/`, `toalla-v030/` y
`series-v030/` (ignorados por git).

### 14.1 Resultado

| Caso | Pico (gotas/L) | t pico | Final (gotas/L) | Tolerancia |
|---|---|---|---|---|
| Secador | **65,625** | 6,50 s | **21,875** | [9.750, 39.000] |
| Toalla | 0,0 | — | 0,0 | < 2.000 |

**Veredicto: FUERA DE TOLERANCIA, SIN VÍDEO.** El pico está 149× por
debajo del mínimo (9.750 / 65,625) y 297× por debajo del reel
(19.500); el final, 445× por debajo del mínimo. Peor que v0.3.0
(343,8 / 93,8): el pico cayó 5,2× y el final 4,3×. La serie del
secador oscila entre ~19 y ~66 gotas/L sin subida tardía (máximo
65,625 a 6,5 s; 56,25 a 10 s; 21,875 a 14 s). La toalla sigue en 0,0.

### 14.2 Por qué falló la hipótesis del ángulo

El piloto a 2 s (§13.1) prometía lo contrario: a 40° las gotas
subían más alto (COM z 1,31 m) y la zona ascendía (+0,45 m/s). La
corrida completa invierte el cuadro:

| Medida (14 s) | v0.3.0 (34°) | v0.4.0 (40°) |
|---|---|---|
| COM z gotas | 1,04 m | 0,85 m |
| Frac. gotas z>1,4 m | 0,359 | 0,269 |
| \|U\| media en zona | 4,84 m/s | 7,00 m/s |
| U_z media en zona | −2,72 m/s | +0,51 m/s |
| Gotas en zona | 15.000 | 3.500 |

El chorro a 40° mueve el aire de la zona MÁS RÁPIDO (7,00 vs
4,84 m/s) y la U_z ascendente (+0,51 m/s) convierte la zona en un
corredor vertical de tránsito: las gotas la atraviesan y salen por
arriba en lugar de quedarse. En v0.3.0 el flujo descendente (−2,72 m/s)
las traía desde el retorno y las retenía más tiempo. El piloto a 2 s
midió el levantamiento transitorio, no el balance cuasi-estacionario
que manda a 6–14 s: la lección de §11.1 se confirma. El cambio de
ángulo queda REFUTADO como vía para cerrar la brecha.

### 14.3 Siguiente propuesta (sin autorizar)

Queda la otra opción que Francisco no eligió en v0.3.0: **reducir la
recirculación** (limitar la salida/ventilación para que el aire con
gotas permanezca más tiempo en el baño). Advertencia honesta: ni
siquiera esa vía garantiza cerrar una brecha de 149× — el límite de
fondo es el presupuesto de agua (0,65 mL, 10⁷ gotas; el mínimo de la
tolerancia exige 1,56×10⁶ gotas simultáneas en la zona, el 15,6 % de
todas las inyectadas, y el reel 31 %). Antes de otra corrida larga
conviene revisar con Francisco dónde mide el reel su concentración:
si su volumen está pegado a las manos, sus 19.500 gotas/L no son
comparables con nuestra zona de respiración (160 L a 0,5–1,3 m de la
pared).

Tests v0.4.0: 10 passed / 7 failed. Fallan, como corresponde, el pico
del secador, el valor final y los 5 de vídeo (no hay vídeo). Pasan la
alineación del NPZ (bandas actualizadas al pico 6,5 s: NPZ 9.000,
CSV 10.500; final NPZ 2.000, CSV 3.500, con submuestra a 6.000
parcelas), el ángulo (40°, impacto en x = 0,31 m), la toalla en 0,0
y el cociente final.

## 15. Modelo v0.5.0 (autorizado 2026-12-04 19:16 CST)

Cambio de modelo autorizado por Francisco con alcance exacto: **reducir
la recirculación** (la otra opción no elegida en v0.3.0, ver §12 y
§14.3), limitando la salida/ventilación. Cambios respecto a la v0.4.0
(§13), todos en `openfoam/generar_caso.py`:

- **Salida reducida a un tercio** (antes 0,09 m², ahora 0,03 m²): la
  rejilla `salida` pasa de z 2,10-2,40 m a solo su banda superior
  z 2,30-2,40 m (0,30 m × 0,10 m). Las caras del tramo inferior
  (z 2,10-2,30 m) pasan a ser pared: las gotas que llegan ahí
  rebotan (e = 0,2) en vez de escapar del dominio. El chorro sigue a
  120 m/s y 40°, la malla sigue teniendo 100.152 celdas (el corte
  extra en z = 2,30 m parte el tramo 2,10-2,40 m en 4 + 2 celdas de
  0,05 m sin cambiar el total; la malla es geométricamente idéntica
  a la de v0.4.0, solo añade una frontera interna de bloque).
- La salida completa (0,09 m²) se conserva como opción
  (`--salida completa`) para el piloto de control.
- Sin cambios en la inyección, el agua (0,654 mL), el Co 3,0, los
  6 subdominios ni el ángulo (40°).

### 15.1 Justificación física y advertencia honesta (antes de correr)

**Lo que la salida sí puede hacer.** En `cloudProperties` las gotas
que tocan `salida` escapan del dominio y las que tocan `paredes`
rebotan. Al achicar la salida, las gotas que llegaban al tramo
inferior de la rejilla ya no escapan: rebotan y vuelven al aire del
baño, donde pueden recircular hacia la zona. El mecanismo que se
prueba es la retención por rebote, no un cambio de caudal.

**Lo que la salida NO puede hacer.** El chorro es `fixedValue`
(120 m/s por 0,036 m²), así que el caudal de aire es FIJO en
4,32 m³/s, salga por donde salga: el baño (7,68 m³) renueva su aire
cada 1,78 s gobierne quien gobierne la salida. En flujo
incompresible, el tamaño de la salida no cambia el caudal ni la
velocidad de la gran recirculación (que la fija el momento del
chorro, ~622 N); solo cambia el flujo cerca de la propia rejilla y
qué gotas escapan por ella. El efecto esperado sobre |U| en la zona
es pequeño, y el piloto lo mide antes de la corrida completa.

**Techo de mezcla uniforme: ninguna retención basta.** Con 10⁷ gotas
inyectadas en 7.680 L de baño, si todas quedaran en el aire y se
mezclaran uniformemente, la concentración sería 10⁷ / 7.680 ≈
**1.302 gotas/L en cualquier punto del baño, incluida la zona**.
El mínimo de la tolerancia (9.750) es 7,5× ese techo, y el reel
(19.500) 15×. Retener más gotas solo acerca la zona a su techo de
1.302; llegar a 9.750 exigiría además que la zona concentrara 7,5×
por encima del promedio del baño (un penacho estrecho que la
atraviese, no una recirculación ancha), o 7,5× más agua (4,9 mL por
secado, imposible con la película de unas manos). **Por eso la
v0.5.0, aunque el piloto salga bien, casi seguro sigue fuera de
tolerancia: su veredicto honesto es medir cuánto retiene la salida
reducida, no prometer el 9.750.**

### 15.2 Dónde mide el reel su concentración (revisión)

El reel de AeroJAX CFD muestra una gráfica en vivo de aerosol en la
zona de respiración (0-14 s) con pico 19.500 gotas/L, pero no define
en pantalla el volumen de medida. La comparación con nuestro modelo
depende enteramente de ese volumen:

| Volumen de medida | Gotas en él al pico del reel | Fracción de las 10⁷ inyectadas |
|---|---|---|
| 160 L (nuestra zona) | 3.120.000 | 31,2 % |
| 80 L | 1.560.000 | 15,6 % |
| 25 L | 487.500 | 4,9 % |
| 10 L | 195.000 | 1,95 % |

Un penacho denso junto a las manos puede contener el 2-5 % de las
gotas en 10-25 L (una caja de ~30×30×30 cm alrededor del penacho son
27 L): con ese volumen, las 19.500 gotas/L del reel son físicamente
plausibles sin contradecir nuestro presupuesto de agua. Con nuestra
zona de 160 L (x 0,5-1,3 m, y 0,55-1,05 m, z 1,4-1,8 m), el mismo
penacho se diluye 6-16× y el pico cae a 1.200-3.250 gotas/L, del
orden de nuestro techo de mezcla uniforme (1.302). **Conclusión: los
19.500 del reel solo son comparables con nuestra zona si su volumen
de medida es también ~160 L; si mide un volumen pequeño pegado a las
manos o al penacho, su número no es comparable con el nuestro y la
brecha de 149× es en gran parte un artefacto del volumen de medida,
no un fallo del modelo.** No se puede verificar desde el reel (la
gráfica no define la sonda); queda como pregunta abierta para
Francisco: si el reel mide en pequeño, la calibración correcta sería
medir también en pequeño (una sonda de ~25 L en el penacho) o
aceptar que el modelo reducido no reproduce el número del reel.

### 15.3 Pilotos de salida (2 s, 2026-12-04 ~19:30–20:15 CST, HAL)

Control (salida completa 0,09 m²) contra variante (salida reducida
0,03 m²), secador solo, 40°, 120 m/s, Co 3,0, 6 subdominios, núcleos
0–5, `nice -n 19`. Guion nuevo `openfoam/correr_piloto_salida.sh`;
resultados en `openfoam/pilotos/resultados_piloto_salida.jsonl`
(ignorado por git). Métricas nuevas en `diagnostico_piloto.py`:
parcelas y gotas totales en el aire, COM z y fracción con z > 1,4 m.

| Métrica a 2 s | Control (completa) | Reducida | Cambio |
|---|---|---|---|
| U media en zona | 6,50 m/s | 6,71 m/s | +3,3 % |
| U máx en zona | 16,79 m/s | 16,75 m/s | −0,2 % |
| U_z media | +0,446 m/s | +0,218 m/s | −51 % (sigue ascendente) |
| U_x media | −4,34 m/s | −4,64 m/s | +6,9 % (más negativa) |
| Parcelas en zona | 4 (12,5 gotas/L) | 5 (15,6 gotas/L) | +1 parcela (ruido: 1 parcela = 3,125 gotas/L) |
| Parcelas totales en aire | 2.984 (1.492.000 gotas) | 2.936 (1.468.000 gotas) | −1,6 % |
| COM z | 1,290 m | 1,338 m | +3,7 % |
| Fracción z > 1,4 m | 0,492 | 0,508 | +3,2 % |

**Veredicto del piloto: la salida reducida no retiene más gotas.**
El control reproduce la basal v0.4.0 a 2 s casi exacta (U media
6,50 contra 6,501; U_z +0,446 contra +0,445; 4 parcelas en zona,
12,5 gotas/L): la refactorización de la malla no cambió la solución.
Con la salida reducida hay 48 parcelas MENOS en el aire (−1,6 %,
dentro del ruido estocástico de la inyección) y el gas en la zona es
incluso un poco más rápido (|U| +3,3 %). El COM z y la fracción alta
suben ~3–4 %, marginal y compatible con el ruido. La U_z media cae a
la mitad, pero sigue siendo pequeña frente a |U| (0,22 contra 6,71)
y ascendente. Es lo que anticipaba §15.1: el caudal lo fija el
chorro, y la rejilla solo decide escape contra rebote. Se corrió la
completa igualmente, porque el piloto mide el transitorio y el
veredicto es el balance cuasi-estacionario a 6–14 s.

### 15.4 Corrida completa v0.5.0 (2026-12-04 20:19–23:17 CST, HAL)

Secador 20:19–~22:56 (ExecutionTime 9.436 s ≈ 2,62 h) + toalla
~14,6 min (877 s), 6 subdominios, núcleos 0–5, `nice -n 19`,
Co máx 3,0, 14 s simulados, 29 instantes, `exit=0` y reconstrucción
`exit=0` en ambos casos. Casos preservados de v0.4.0 en
`secador-v040/`, `toalla-v040/` y `series-v040/` (ignorados por git).

| Caso | Pico (gotas/L) | t pico | Final (gotas/L) | Tolerancia |
|---|---|---|---|---|
| Secador | **65,625** | 10,50 s | **21,875** | [9.750, 39.000] |
| Toalla | 0,0 | — | 0,0 | < 2.000 |

**Veredicto: FUERA DE TOLERANCIA, SIN VÍDEO.** El pico está 149× por
debajo del mínimo (9.750 / 65,625) y 297× por debajo del reel
(19.500); el final, 446× por debajo del mínimo. **Los valores son
idénticos a v0.4.0 (65,625 y 21,875): la salida reducida no cambió
ni el pico ni el final** — solo el instante del pico (6,5 → 10,5 s)
y la forma de la curva (la serie v0.5.0 difiere de la v0.4.0 en los
28 instantes no nulos; meseta de 18–21 parcelas entre 7 y 10,5 s,
luego caída a 7 parcelas a 14 s). La toalla sigue en 0,0.

**Por qué falló la hipótesis de la salida reducida.** La
recirculación que vacía la zona la fija el momento del chorro
(~622 N), no la rejilla: el piloto ya midió retención cero (−1,6 %
de parcelas en el aire) y la corrida completa lo confirma con el
pico y el final idénticos a v0.4.0. El rebote en el tramo inferior
de la rejilla devuelve gotas al baño, pero el baño las vuelve a
barrer hacia la zona y fuera de ella al mismo ritmo: el balance
cuasi-estacionario no se mueve. El techo de mezcla uniforme
(1.302 gotas/L, §15.1) sigue siendo el límite, y el pico medido
(65,6) es 20× menor que ese techo: ni siquiera la mezcla uniforme
se alcanza en la zona, porque las gotas transitan (residencia
~0,1 s) en vez de acumularse. **Las dos palancas del modelo reducido
quedan refutadas: el ángulo (v0.4.0) y la salida (v0.5.0).**

Tests v0.5.0: 11 passed / 7 failed. Fallan, como corresponde, el
pico del secador, el valor final y los 5 de vídeo (no hay vídeo).
Pasan la alineación del NPZ (bandas actualizadas al pico 10,5 s:
NPZ 5.500, CSV 10.500; final NPZ 3.000, CSV 3.500 — la submuestra a
6.000 parcelas recoge solo ~la mitad de las gotas en el pico,
documentado en el test), la salida reducida (0,03 m²), el ángulo
(40°), la toalla en 0,0 y el cociente final.

### 15.5 Qué sigue (sin autorizar)

Queda la pregunta del volumen de medida del reel (§15.2): si el reel
mide en pequeño (~25 L junto al penacho), la calibración correcta es
medir también en pequeño (una sonda de ~25 L en el penacho, con el
mismo modelo y la misma agua) o aceptar que el modelo no reproduce
el número del reel. Con el mismo penacho, 19.500 gotas/L en 25 L son
487.500 gotas (4,9 % de las inyectadas), físicamente plausibles. Las
demás vías cambiarían el experimento del reel, no el modelo: más agua
(4,9 mL por secado, imposible con la película de unas manos) o un
chorro más lento (el reel usa el chorro real a 120 m/s). Antes de
otra corrida larga, conviene que Francisco decida entre la sonda
pequeña y cerrar el proyecto como refutación honesta del número del
reel en 160 L.

## 16. Modelo v0.6.0 (autorizado 2026-12-05 08:19 CST)

Cambio de modelo autorizado por Francisco con alcance exacto: **medir
también en pequeño** — una sonda de ~25 L en el penacho, ADEMÁS de la
zona de respiración de 160 L que ya se mide. El modelo (malla, chorro,
salida, agua) es **idéntico al de la v0.5.0**: el cambio es solo de
medición, no de física. Pregunta a responder (§15.2, §15.5): ¿la sonda
pequeña alcanza valores del orden del reel (miles de gotas/L)? Si sí,
el número del reel se explica por medir en pequeño; si no, la
refutación se refuerza: ni en 160 L ni en 25 L el modelo llega a
miles.

### 16.1 Diseño de la sonda del penacho

- **Caja: x 0,05–0,35 m, y 0,65–0,95 m, z 0,90–1,18 m** → 0,30 ×
  0,30 × 0,28 = 0,0252 m³ = **25,2 L** (ver §15.2: una caja de
  ~30×30×30 cm alrededor del penacho son 27 L).
- **Toda en aire libre.** z ≥ 0,90 m es la cara superior de las manos
  (bloque sólido x 0–0,35 m, y 0,65–0,95 m, z 0,80–0,90 m); x ≥
  0,05 m evita el parche del chorro en la pared; y es la banda del
  aparato (0,65–0,95 m). El volumen geométrico es el volumen de aire
  libre, así que la concentración no se infla por contar volumen
  sólido.
- **El eje del chorro la cruza en diagonal.** Sale del centro de la
  boca (x = 0, z = 1,16 m) a 40° bajo la horizontal: entra en la caja
  por x = 0,05 m a z = 1,118 m y sale por el fondo (z = 0,90 m) en
  x = 0,31 m. La caja abraza el chorro entre la boca y las manos,
  donde mediría un sensor pegado a las manos o al penacho.
- **Ruido por parcela.** Una parcela del secador son 500 gotas →
  19,8 gotas/L por parcela en la sonda (contra 3,125 en la zona de
  160 L); la toalla, 50 gotas → 1,98 gotas/L por parcela. El conteo en
  la sonda es más grueso por parcela, pero el penacho es denso y hay
  más parcelas que en la zona.
- **Qué necesitaría la sonda para entrar en tolerancia.** 9.750
  gotas/L × 25,2 L = 245.700 gotas a la vez = **2,46 % de las 10⁷
  inyectadas**. Es físicamente posible en principio (el penacho
  concentra), a diferencia de la zona de 160 L, que necesitaría el
  15,6 %. El techo de mezcla uniforme (1.302 gotas/L, §15.1) es el
  promedio del baño; la sonda necesita 7,5× ese promedio, solo
  posible si el penacho concentra ahí. Esa es exactamente la hipótesis
  que se mide.
- **Implementación.** `postprocesar.py` generaliza
  `concentracion_en_zona` a `concentracion_en_caja` (caja y volumen
  como parámetros) y añade `concentracion_en_sonda`; `procesar_caso`
  escribe `series/sonda_<caso>.csv` y el resumen con
  `pico_sonda_gotas_L`, `t_pico_sonda_s` y `final_sonda_gotas_L`;
  `diagnostico_piloto.py` mide también la sonda. Tests nuevos:
  `test_modelo.py` (volumen 25,2 L, aire libre, cruce del eje del
  chorro, modelo sin cambios) y `test_calibracion.py` (serie de la
  sonda, pico en tolerancia, sonda más densa que la zona).

### 16.2 Piloto de la sonda (2 s, 2026-12-05 08:24–08:46 CST, HAL)

Secador solo, salida reducida, 40°, 120 m/s, Co 3,0, 6 subdominios,
núcleos 0–5, `nice -n 19`. Guion nuevo
`openfoam/correr_piloto_sonda.sh`; resultado en
`openfoam/pilotos/resultados_piloto_sonda.jsonl` (run `exit=0`,
reconstruct `exit=0`).

| Métrica a 2 s | Zona (160 L) | Sonda (25,2 L) |
|---|---|---|
| Parcelas | 5 | 13 |
| Gotas | 2.500 | 6.500 |
| Concentración (gotas/L) | 15,625 | **257,9** |

- Gas en zona: U media 6,71 m/s, U_z +0,218 m/s, U_x −4,64 m/s,
  U máx 16,75 m/s — reproduce el piloto v0.5.0 de salida reducida
  casi exacto (6,71, +0,218, −4,64): el modelo no cambió, como debe
  ser.
- Totales en el aire: 2.936 parcelas (1.468.000 gotas), COM z
  1,338 m, fracción z > 1,4 m 0,508 — idénticos al piloto v0.5.0.

**Veredicto del piloto: la sonda mide 16,5× más densa que la zona a
2 s (257,9 contra 15,6 gotas/L), pero sigue 38× por debajo del mínimo
de la tolerancia (9.750) y 76× por debajo del reel (19.500).** A 2 s
la inyección lleva solo 2 s de 10 s; el balance cuasi-estacionario a
6–14 s puede ser mayor (en v0.4.0/v0.5.0 el pico en zona fue ~4–5× el
valor a 2 s), así que el piloto no cierra la pregunta: se corrió la
completa.

### 16.3 Corrida completa v0.6.0 (2026-12-05 08:46–12:16 CST, HAL)

Secador 08:46–~11:59 (ExecutionTime 11.483 s ≈ 3,19 h; más lenta que
la v0.5.0, 2,62 h, porque HAL compartía 4 núcleos con el
cilindro-reynolds-openfoam) + toalla ~16,5 min (990 s), 6 subdominios,
núcleos 0–5, `nice -n 19`, Co máx 3,0, 14 s simulados, 29 instantes,
`exit=0` y reconstrucción `exit=0` en ambos casos. Casos preservados
de v0.5.0 en `secador-v050/`, `toalla-v050/` y `series-v050/`
(ignorados por git).

| Caso | Zona pico (gotas/L) | Zona final | Sonda pico (gotas/L) | Sonda final | Sonda en aire pico | Sonda en aire final |
|---|---|---|---|---|---|---|
| Secador | **65,625** a 10,50 s | 21,875 | **476,2** a 9,00 s | 99,2 | **377,0** a 9,00 s | 99,2 |
| Toalla | 0,0 | 0,0 | 7.757,9 a 10,00 s | 7.696,4 | 543,7 a 1,00 s | 0,0 |

**Veredicto: FUERA DE TOLERANCIA, SIN VÍDEO.** La sonda del secador
llega a 476,2 gotas/L (377,0 solo en el aire), 20,5× por debajo del
mínimo de la tolerancia (9.750 / 476,2) y 41× por debajo del reel
(19.500); en el aire, 25,9× y 51,7×. **La sonda pequeña NO alcanza el
orden del reel: la refutación se refuerza — ni en 160 L ni en 25 L
el modelo llega a miles.**

- **La zona es idéntica a v0.4.0/v0.5.0** (65,625 a 10,50 s, final
  21,875): el modelo no cambió, como exige el diseño (§16.1). La
  sonda es la única medición nueva.
- **La sonda sí es más densa que la zona** (476,2 contra 65,6: 7,3×;
  en el piloto a 2 s era 16,5×), pero el techo de mezcla uniforme
  (1.302 gotas/L, §15.1) ya está 7,5× por debajo del mínimo: la sonda
  llega solo al 37 % de ese techo (476,2 / 1.302). El penacho
  concentra sobre la zona, pero el chorro barre las gotas fuera del
  baño tan rápido (renovación cada 1,78 s) que ni el penacho
  acumula: en la sonda el secador tiene solo 12–24 parcelas a la vez
  (residencia ~0,01–0,1 s) y el pico cae en cuanto termina la
  inyección (de 476,2 a 9,0 s a 119,0 a 10,5 s y 99,2 a 14 s).
- **El orden del reel tampoco se reproduce.** En el aire, los picos
  son secador 377,0 y toalla 543,7: la toalla llega (brevemente) MÁS
  alta, no 22× más baja como en el reel; y al final del ciclo la
  sonda en aire marca secador 99,2 contra toalla 0,0. El número crudo
  de la toalla (7.757,9) no es aerosol: es el artefacto de §16.4.
- Tests v0.6.0: **16 passed / 8 failed**. Fallan, como corresponde,
  el pico del secador en zona, el valor final y el pico de la sonda
  en tolerancia (los tres veredictos), y los 5 de vídeo (no hay
  vídeo). Pasan los 10 de modelo (incluidos los 3 nuevos de la
  sonda), la serie de la sonda, la sonda más densa que la zona y el
  resto de calibración.

### 16.4 Artefacto de la sonda en la toalla: gotas sobre las manos

El número crudo de la sonda en la toalla (7.757,9 gotas/L) **no es
aerosol en el aire**: son gotas reposando sobre las manos. La sonda
empieza en z = 0,90 m, justo la cara superior de las manos, y las
gotas de la toalla caen esos pocos centímetros y se quedan pegadas
ahí (interacción de la nube con el parche `manos`).

- En el pico (10,00 s): 3.910 parcelas en la sonda, 195.500 gotas,
  de las que **185.200 (94,7 %) están a z ≤ 0,905 m**; solo 10.300
  están en el aire (408,7 gotas/L). En el final (14,00 s): las
  **193.950 gotas están todas a z = 0,900 m exacto** (z media 0,900
  m); en el aire, 0,0 gotas/L.
- La serie cruda sube casi lineal (+~397 gotas/L cada 0,5 s) hasta
  7.757,9 a 10 s y se queda plana ~7.700 hasta 14 s: acumulación
  pura, sin salida. Las 195.500 gotas en la sonda son el 97,8 % de
  las 200.000 que inyecta la toalla en todo el ciclo. Ninguna llega
  a la zona de respiración (0,0).
- En el secador el artefacto es menor: en su pico (9,00 s) solo
  ~1.500 de 12.000 gotas están pegadas (12,5 %); el resto está en
  el aire porque el chorro las arrastra.
- **Corrección: serie en el aire.** `serie_sonda_aire.py` recalcula
  la sonda desde los VTK completos (sin la submuestra del NPZ)
  contando solo z > 0,905 m, y escribe
  `series/sonda_aire_<caso>.csv`: secador pico 377,0 a 9,00 s,
  final 99,2; toalla pico 543,7 a 1,00 s (el primer soplo, antes de
  asentarse), final 0,0. Esos son los números comparables con el
  aerosol del reel. La verificación está en
  `verificar_sonda_toalla.py` (desglose por instante desde el NPZ).
- **Lección de diseño:** el suelo de una sonda no debe coincidir
  con una superficie sólida. Si la pregunta se revisita, la sonda
  debe flotar entera en el aire (p. ej. z 1,00–1,28 m) o el análisis
  debe excluir las parcelas reposando, como se hace aquí con la
  serie en el aire.

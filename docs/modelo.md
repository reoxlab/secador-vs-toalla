# Secador vs toalla — modelo

Versión Reox Lab del reel de AeroJAX CFD («Hand-dryer vs paper-towel»):
un secador de chorro frente a una toalla de papel en un baño pequeño.
Se mide el aerosol en la zona de respiración, en gotas por litro.

> **Estado (2026-12-04): posproceso terminado y números medidos, pero la
> calibración está FUERA de tolerancia (ver §7). No hay vídeo todavía:
> el veredicto con los números del reel no se sostiene con este modelo
> reducido. Propuesta de corrección en §8.**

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

## 8. Propuesta para v0.2.0 (pendiente de autorización)

Re-simular con el modelo corregido: las manos como obstáculo bajo la
boca del aparato (o inyección en la zona de las manos, z ~0,9 m, con
dispersión) para que el chorro rebote y forme el penacho ascendente,
y/o malla más fina (0,05 m) y modelo de turbulencia (k-ω SST) para
resolver la mezcla. Requiere autorización expresa para re-correr
OpenFOAM en HAL; el cierre actual es solo posproceso, render, tests,
docs, commit y push.

## 9. Vídeo (pendiente)

Estructura prevista (36 s a 24 fps, 1080×1920): tarjeta de título
(0–2 s), simulación a mitad de velocidad (2–28 s, tres franjas como el
original: gráfica arriba, vistas laterales en medio, vistas en planta
abajo), veredicto con los números medidos (28–32 s) y tarjeta de
suscripción (32–36 s, lema «Ciencia y tecnología sin humo», @reoxlab).
Música: «Heroic Age» de Kevin MacLeod (CC-BY 3.0), en
`assets/heroic-age.mp3`. **No renderizado**: sin veredicto válido no
hay vídeo que entregar.

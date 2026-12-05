#!/bin/bash
# Pilotos de ángulo del chorro v0.4.0 (secador-vs-toalla): 40, 45, 55 y 65°.
#
# Cada piloto corre solo el secador 2,0 s simulados (Co 3,0, 6 subdominios,
# núcleos 0-5, nice 19, sin estorbar a DistroRL Lote 5 ni a los demás
# coordinadores en HAL) y lo diagnostica con diagnostico_piloto.py
# (gas y gotas en la zona de respiración a 2 s).
#
# Uso: nohup ./correr_pilotos.sh > correr_pilotos.out 2>&1 &
# Al terminar escribe pilotos/PILOTOS_TERMINADOS y añade un JSON por
# ángulo a pilotos/resultados_pilotos.jsonl (además del registro en
# pilotos/pilotos.log).
source /opt/openfoam14/etc/bashrc
cd /home/rixuko/secador-vs-toalla/openfoam
mkdir -p pilotos
: > pilotos/resultados_pilotos.jsonl
for angulo in 40 45 55 65; do
    echo "=== piloto ángulo $angulo ===" | tee -a pilotos/pilotos.log
    python3 generar_caso.py "pilotos/angulo-$angulo" --angulo "$angulo" --tiempo-final 2.0 >> pilotos/pilotos.log 2>&1
    ( cd "pilotos/angulo-$angulo/secador" && rm -rf processor* && nice -n 19 taskset -c 0-5 blockMesh > log.blockMesh 2>&1 && nice -n 19 taskset -c 0-5 decomposePar > log.decomposePar 2>&1 && nice -n 19 taskset -c 0-5 mpirun --bind-to none -np 6 denseParticleFoam -parallel > log.run 2>&1 )
    echo "angulo $angulo run exit=$?" | tee -a pilotos/pilotos.log
    ( cd "pilotos/angulo-$angulo/secador" && nice -n 19 taskset -c 0-5 reconstructPar > log.reconstructPar 2>&1 )
    echo "angulo $angulo reconstruct exit=$?" | tee -a pilotos/pilotos.log
    python3 diagnostico_piloto.py "pilotos/angulo-$angulo/secador" "$angulo" >> pilotos/resultados_pilotos.jsonl 2>> pilotos/pilotos.log
done
echo TERMINADO > pilotos/PILOTOS_TERMINADOS

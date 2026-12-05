#!/bin/bash
# Pilotos de salida v0.5.0 (secador-vs-toalla): salida completa (0,09 m²,
# control v0.4.0) y salida reducida (0,03 m², v0.5.0).
#
# Cada piloto corre solo el secador 2,0 s simulados (Co 3,0, 6 subdominios,
# núcleos 0-5, nice 19, sin estorbar a los demás coordinadores en HAL)
# y lo diagnostica con diagnostico_piloto.py (gas y gotas en la zona de
# respiración a 2 s + distribución vertical de todas las gotas: centro
# de masa en z y fracción por encima de 1,4 m).
#
# Uso: nohup ./correr_piloto_salida.sh > correr_piloto_salida.out 2>&1 &
# Al terminar escribe pilotos/PILOTO_SALIDA_TERMINADO y añade un JSON por
# variante a pilotos/resultados_piloto_salida.jsonl (además del registro
# en pilotos/piloto_salida.log).
source /opt/openfoam14/etc/bashrc
cd /home/rixuko/secador-vs-toalla/openfoam
mkdir -p pilotos
: > pilotos/resultados_piloto_salida.jsonl
for variante in completa reducida; do
    echo "=== piloto salida $variante ===" | tee -a pilotos/piloto_salida.log
    python3 generar_caso.py "pilotos/salida-$variante" --angulo 40 --salida "$variante" --tiempo-final 2.0 >> pilotos/piloto_salida.log 2>&1
    ( cd "pilotos/salida-$variante/secador" && rm -rf processor* && nice -n 19 taskset -c 0-5 blockMesh > log.blockMesh 2>&1 && nice -n 19 taskset -c 0-5 decomposePar > log.decomposePar 2>&1 && nice -n 19 taskset -c 0-5 mpirun --bind-to none -np 6 denseParticleFoam -parallel > log.run 2>&1 )
    echo "salida $variante run exit=$?" | tee -a pilotos/piloto_salida.log
    ( cd "pilotos/salida-$variante/secador" && nice -n 19 taskset -c 0-5 reconstructPar > log.reconstructPar 2>&1 )
    echo "salida $variante reconstruct exit=$?" | tee -a pilotos/piloto_salida.log
    python3 diagnostico_piloto.py "pilotos/salida-$variante/secador" 40 "salida-$variante" >> pilotos/resultados_piloto_salida.jsonl 2>> pilotos/piloto_salida.log
done
echo TERMINADO > pilotos/PILOTO_SALIDA_TERMINADO

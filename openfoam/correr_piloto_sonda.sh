#!/bin/bash
# Piloto de sonda v0.6.0 (secador-vs-toalla): mide la concentración en la
# sonda del penacho (~25 L entre la boca y las manos) además de la zona
# de respiración, con el mismo modelo de la v0.5.0 (chorro a 120 m/s y
# 40°, salida reducida 0,03 m²). Corre solo el secador 2,0 s simulados
# (Co 3,0, 6 subdominios, núcleos 0-5, nice 19) y lo diagnostica con
# diagnostico_piloto.py, que ya devuelve también las gotas en la sonda.
#
# Uso: nohup ./correr_piloto_sonda.sh > correr_piloto_sonda.out 2>&1 &
# Al terminar escribe pilotos/PILOTO_SONDA_TERMINADO y añade un JSON a
# pilotos/resultados_piloto_sonda.jsonl (además del registro en
# pilotos/piloto_sonda.log).
source /opt/openfoam14/etc/bashrc
cd /home/rixuko/secador-vs-toalla/openfoam
mkdir -p pilotos
: > pilotos/resultados_piloto_sonda.jsonl
echo "=== piloto sonda (v0.6.0) ===" | tee -a pilotos/piloto_sonda.log
python3 generar_caso.py "pilotos/sonda" --angulo 40 --salida reducida --tiempo-final 2.0 >> pilotos/piloto_sonda.log 2>&1
( cd "pilotos/sonda/secador" && rm -rf processor* && nice -n 19 taskset -c 0-5 blockMesh > log.blockMesh 2>&1 && nice -n 19 taskset -c 0-5 decomposePar > log.decomposePar 2>&1 && nice -n 19 taskset -c 0-5 mpirun --bind-to none -np 6 denseParticleFoam -parallel > log.run 2>&1 )
echo "piloto sonda run exit=$?" | tee -a pilotos/piloto_sonda.log
( cd "pilotos/sonda/secador" && nice -n 19 taskset -c 0-5 reconstructPar > log.reconstructPar 2>&1 )
echo "piloto sonda reconstruct exit=$?" | tee -a pilotos/piloto_sonda.log
python3 diagnostico_piloto.py "pilotos/sonda/secador" 40 "sonda-v060" >> pilotos/resultados_piloto_sonda.jsonl 2>> pilotos/piloto_sonda.log
echo TERMINADO > pilotos/PILOTO_SONDA_TERMINADO

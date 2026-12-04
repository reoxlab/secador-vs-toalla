#!/bin/bash
# Corre los dos casos v0.2.0 (secador y toalla) en serie: malla,
# descomposición en 4 subdominios, corrida en paralelo (núcleos 8-11,
# nice 19) y reconstrucción. No estorba a DistroRL Lote 5 ni al demo
# JAX-FEM (que usan otros núcleos).
# Uso: nohup ./correr_todo.sh > correr_todo.out 2>&1 &
# Al terminar escribe CORRIDAS_TERMINADAS y añade una línea por caso a
# corridas.log con su código de salida.
source /opt/openfoam14/etc/bashrc
cd /home/rixuko/secador-vs-toalla/openfoam
for caso in secador toalla; do
    ( cd "$caso" && rm -rf processor* && nice -n 19 taskset -c 8-11 blockMesh > log.blockMesh 2>&1 && nice -n 19 taskset -c 8-11 decomposePar > log.decomposePar 2>&1 && nice -n 19 taskset -c 8-11 mpirun --bind-to none -np 4 denseParticleFoam -parallel > log.run 2>&1 )
    echo "$caso exit=$?" >> /home/rixuko/secador-vs-toalla/openfoam/corridas.log
    ( cd "$caso" && nice -n 19 taskset -c 8-11 reconstructPar > log.reconstructPar 2>&1 )
    echo "$caso reconstruct exit=$?" >> /home/rixuko/secador-vs-toalla/openfoam/corridas.log
done
echo TERMINADO > /home/rixuko/secador-vs-toalla/openfoam/CORRIDAS_TERMINADAS

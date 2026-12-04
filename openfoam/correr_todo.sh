#!/bin/bash
# Corre los dos casos (secador y toalla) en serie, con nice 10 y un núcleo.
# Uso: nohup ./correr_todo.sh > correr_todo.out 2>&1 &
# Al terminar escribe CORRIDAS_TERMINADAS y añade una línea por caso a
# corridas.log con su código de salida.
source /opt/openfoam14/etc/bashrc
cd /home/rixuko/secador-vs-toalla/openfoam
for caso in secador toalla; do
    ( cd "$caso" && nice -n 10 denseParticleFoam > log.run 2>&1 )
    echo "$caso exit=$?" >> /home/rixuko/secador-vs-toalla/openfoam/corridas.log
done
echo TERMINADO > /home/rixuko/secador-vs-toalla/openfoam/CORRIDAS_TERMINADAS

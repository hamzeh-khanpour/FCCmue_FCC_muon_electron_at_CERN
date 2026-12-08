#!/bin/bash
set -euo pipefail
export PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONPATH
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
mkdir worker_pkg
tar -xzf worker_bundle.tar.gz -C worker_pkg
export PYTHONPATH="$PWD/worker_pkg"
setup=$(/usr/bin/python3 -c 'import json; print(json.load(open("worker_pkg/config/cern_paths.json")).get("worker_setup",""))')
if [[ -n "$setup" ]]; then
  source "$setup"
fi
export PYTHONNOUSERSITE=1
export PYTHONPATH="$PWD/worker_pkg"
worker_python=$(/usr/bin/python3 -c 'import json; print(json.load(open("worker_pkg/config/cern_paths.json")).get("worker_python","/usr/bin/python3"))')
"$worker_python" -c 'import sys, numpy, matplotlib; print("Worker Python:",sys.executable,sys.version); print("NumPy",numpy.__version__,"Matplotlib",matplotlib.__version__)' || { echo 'Worker dependency check failed; inspect the CERN Python environment.' >&2; exit 1; }
"$worker_python" "$PWD/worker_pkg/run.py" worker "$1" "$2" "$3"

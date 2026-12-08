#!/bin/bash
set -euo pipefail
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
unset PYTHONPATH
mkdir worker_pkg
tar -xzf bundle.tar.gz -C worker_pkg
/usr/bin/python3 -c 'import numpy; print(numpy.__version__)'
/usr/bin/python3 worker_pkg/workflow2d.py worker "$1" "$2"

# source me: the clio-core build of ~/sub (hyoklee/core sub/dev-hdf5), reused as is.
UCONN_SCRATCH=${UCONN_SCRATCH:-/lus/flare/projects/IOWarp/hyoklee/uconn}
B=${CLIO_CORE_BIN:-/lus/flare/projects/IOWarp/hyoklee/sub/build-sub/bin}
UCONN_PY=${UCONN_PY:-/lus/flare/projects/IOWarp/hyoklee/sub/venv/bin/python}
export LD_LIBRARY_PATH=$B:/opt/aurora/26.181.0/oneapi/compiler/latest/lib:/home/hyoklee/miniconda3/envs/iowarp/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
export PATH=$B:$PATH
export PYTHONPATH=$B
export CLIO_SERVER_CONF=${CLIO_SERVER_CONF:-$HOME/uconn/bench/uconn/clio_uconn.yaml}
ulimit -c 0   # a client's core dump includes the runtime's shared memory

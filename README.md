# uconn

An LLM wiki for the **UConn Field Machine Monitoring Dataset** (Mai, Mundiwala
and Hu, 2026,
[REIL Datasets 7](https://digitalcommons.lib.uconn.edu/reil_datasets/7/)):
field vibration records from industrial motors, pumps, fans and blowers.

It follows the [LLM wiki pattern](llm-wiki.md) used by
[sub](https://github.com/hyoklee/sub) and
[well](https://github.com/hyoklee/well). Start at [wiki/index.md](wiki/index.md).

## Status

The dataset is ingested into clio-core and identical to the files. The claims in
its abstract and PDF are checked: [results](wiki/concept-paper-vs-data.md).

The dataset and `doc/uconn.pdf` are by Mai, Mundiwala and Hu, under
[CC BY 4.0](doc/LICENSE.txt). The numbers here are computed from their data.

## Run

1. In a browser, download `Dataset.zip`, the main PDF and `LICENSE.txt` from the
   dataset page into one directory.
2. Then:

```bash
bench/uconn/stage.sh <that directory>   # unpack, OMNI file, inventory, doc/uconn.pdf
bench/uconn/run_agent.sh                # clio-agent ingests with CAE and checks the claims
```

To give the agent only the abstract, use `UCONN_PAPER=$PWD/doc/abstract.txt bench/uconn/run_agent.sh`.

To ingest without the agent, and compare every value with the files:

```bash
bench/uconn/clio_run.sh && bench/uconn/ingest.sh
bench/uconn/clio_run.sh stop
```

## Layout

| Path | What |
|---|---|
| `wiki/` | the LLM-maintained wiki ([schema](wiki/CLAUDE.md)) |
| `doc/` | the paper and reports |
| `omni/make_omni.py` | writes the clio-core CAE OMNI file |
| `src/ref/` | `h5_inventory.py`, `compare_cte.py` (clio-core against the files), `check_claims.py`, `check_overall.py` |
| `bench/uconn/` | runtime config, staging, ingest, CTE reader, agent runner and prompt |

It uses the clio-core build of `sub` (hyoklee/core `sub/dev-hdf5`) and the
clio-agent install in `~/.local/share/clio-dev`.

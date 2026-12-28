# Log (newest first)

## 2026-12-28 — clio-agent run on the PDF
- It agrees on the main results. Following its lead, `check_overall.py` found
  that `overall` breaks its own formula in `asset_2076943/node_2`.

## 2026-12-28 — PDF and licence read
- The owner added both to `doc/`. The licence is CC BY 4.0.
- Re-ingested (identical again) and checked eleven more claims from the PDF.

## 2026-12-28 — real data ingested, abstract checked
- `Dataset.zip` came from the owner's Gofile share. 50 files, 4,512 datasets
  ingested with CAE and identical to the files.
- Checked nine abstract claims with `check_claims.py`; clio-agent ran its own
  ingest and check. Verdicts in [Paper vs data](concept-paper-vs-data.md).
- `run_agent.sh` takes a text file as the paper; `compare_cte.py` also compares
  attributes.

## 2026-12-27 — CAE: browser-check detection and manual downloads
- Added to hyoklee/core, branch `feat/cae-manual-download`.
- Correction: this wiki said that `clio-cae` returns before the data is in. It
  waits for each transfer.

## 2026-12-27 — wiki created; real data blocked
- Read the dataset's landing page. The PDF, `Dataset.zip` and `LICENSE.txt`
  are behind a Cloudflare browser check (HTTP 403). No mirror found. Nothing
  real was ingested and no claim was checked.
- Built the staging, OMNI, ingest, comparison and clio-agent scripts and tested
  them on synthetic HDF5 files. Two bugs found and fixed: `file::` stored HDF5
  as raw bytes, and `cte_read.datasets()` counted non-HDF5 files.
- Listed nine claims from the abstract as pending.

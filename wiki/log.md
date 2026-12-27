# Log (newest first)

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

# Concept: ingesting local HDF5 files with CAE

## Real data

On 2026-12-28 CAE ingested the 50 files of the
[dataset](source-digital-commons.md). All 4,512 datasets (1,122,874,320 bytes)
and all 2,400 file and group attribute sets are identical to the files
([compare.json](../bench/uconn/results/compare.json)). Ingest and value
comparison together took about 6 s with a RAM tier.

CAE keeps files and groups as tags of their own, which hold their HDF5
attributes: `cte_read.attributes("uconn/field_machines/<file>[/<group>]")`.

## Synthetic tests

Measured with clio-core `sub/dev-hdf5` (c09dc9aa8) on three **synthetic** HDF5
files, 108,003,486 bytes in 18 datasets, on 2026-12-27.

- **Use `hdf5::<path>`, not `file::<path>`.** CAE's `AssimilatorFactory` picks
  the assimilator from the source protocol. `file::` with `format: "hdf5"`
  stored the files as raw bytes, reported success and made no dataset tags.
  [make_omni.py](../omni/make_omni.py) writes the right protocol.
- **Transfers run in order, and `clio-cae` waits for them** (CAE README and
  `Runtime::ParseOmni`), although its closing note calls the assimilation
  asynchronous. [ingest.sh](../bench/uconn/ingest.sh) still checks with
  [compare_cte.py](../src/ref/compare_cte.py) that every dataset matches the
  file in dtype, shape and bytes.
- **Covered by the test:** gzip-chunked float64, contiguous float32 and int64,
  fixed-length and variable-length strings, a scalar, and a group name with a
  space. All 18 datasets were identical.
- **Tags:** `uconn/field_machines/<path in the zip>/<HDF5 path>`.

The zip is unpacked first, as CAE reads zip members only from web sources.

## clio-agent smoke test

[run_agent.sh](../bench/uconn/run_agent.sh) with muse-spark-bf16 on Tara, on
the same synthetic files and a five-line synthetic "paper" (2026-12-27):

- The agent ran `clio-cae` itself. An independent `compare_cte.py` afterwards
  found all 18 datasets identical.
- It reproduced the three true claims and rejected the planted false one
  (250,000 samples per asset; the files hold 200,000 to 200,002).
- The files and the paper both said they were synthetic, so this tests the
  path, not the quality of the agent's judgement on real data.
- It found that `cte_read.datasets()` also counted a README. Fixed.
- Minerva has retired muse-spark-bf16 (HTTP 410), so Tara is the default.
- clio-agent runs here without its OS sandbox: Aurora's login node does not
  allow unprivileged user namespaces. Its commands can write anywhere the
  user can.

## Browser-only downloads in CAE

hyoklee/core branch `feat/cae-manual-download` (from `dev` 94beb6797, not
merged). CAE does not try to pass a browser check.

- **Detection:** on `cf-mitigated: challenge`, CAE stops at the first request
  and `clio-cae` names the transfer and the URL. Confirmed on this dataset's
  `LICENSE.txt` link on 2026-12-27.
- **`local_copy:` and `sha256:`** in an OMNI transfer: `src` keeps the https URL
  as the origin, and the downloaded file is checked and ingested instead.
- It does not open zips, so `Dataset.zip` is still unpacked by
  [stage.sh](../bench/uconn/stage.sh).
- 51 CAE tests pass, and a synthetic HDF5 file came through identical.

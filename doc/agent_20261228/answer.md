# UConn Field Machine Monitoring Dataset — Verification Report

**Source document:** [paper.txt](workspace-file:/lus/flare/projects/IOWarp/hyoklee/uconn/agent_runs/tara_muse-spark-bf16_20261228_013354/paper.txt) — abstract from https://digitalcommons.lib.uconn.edu/reil_datasets/7 (read 2026-12-28). Full document not available; all checkable claims come from that abstract.

**Dataset description:** [omni.yaml](workspace-file:/lus/flare/projects/IOWarp/hyoklee/uconn/agent_runs/tara_muse-spark-bf16_20261228_013354/omni.yaml) — clio-core CAE OMNI file with 50 `hdf5::` transfers from `/lus/flare/projects/IOWarp/hyoklee/uconn/ref/Data/asset_*.h5` to `iowarp::uconn/field_machines/Data/asset_*.h5`.

**Read method:** `source ./clio_env.sh` then `clio-cae omni.yaml` (exit 0, no output on success). All numbers below are computed **from clio-core only** via `$UCONN_PY` (`/lus/flare/projects/IOWarp/hyoklee/sub/venv/bin/python`) and `import cte_read as cr` as documented in [cte_read.py](workspace-file:/lus/flare/projects/IOWarp/hyoklee/uconn/agent_runs/tara_muse-spark-bf16_20261228_013354/cte_read.py). The script that reproduces every number in this report is [verify.py](workspace-file:/lus/flare/projects/IOWarp/hyoklee/uconn/agent_runs/tara_muse-spark-bf16_20261228_013354/verify.py); run with `source ./clio_env.sh && $UCONN_PY verify.py`.

---

## 1. Ingestion

```
$ source ./clio_env.sh
$ clio-cae omni.yaml   # exit 0
$ $UCONN_PY -c "import cte_read as cr; print(len(cr.tags()), len(cr.datasets()))"
6912 4512
```

| Item | Count | Evidence |
|------|-------|----------|
| **Files ingested** | **50** HDF5 files | `len([t for t in cr.tags() if t.endswith('.h5')]) == 50`; matches `grep -c "src:" omni.yaml == 50` and `HashedAssetID` uniqueness == 50. File list `uconn/field_machines/Data/asset_*.h5`. |
| **HDF5 datasets ingested** | **4512** | `len(cr.datasets()) == 4512`. Each channel contributes `timestamps` + `values` = 2 datasets; 2256 channel-groups × 2 = 4512. Every file has datasets: `missing == []`. |
| **Total tags** | **6912** | 50 file tags + 94 node tags + 2256 channel-group tags + 4512 dataset tags = 6912. |
| **Nodes** | **94** across 50 assets | `node_2`:39, `node_3`:22, `node_1`:20, `node_4`:13. Per-file nodes: 1 node →23 files (48 datasets), 2 nodes →16 files (96 datasets), 3 nodes →5 files (144 datasets), 4 nodes →6 files (192 datasets). |
| **Channel groups** | **2256** | 94 nodes × 24 channels/node = 2256. Each group tagged `uconn/field_machines/Data/<asset>.h5/<node>/<axis>_<band>_rms`. |

Ingestion **succeeded** and `cte_read.datasets()` lists HDF5 datasets for every file.

---

## 2. Claims verification

Each row states the paper's wording, the value computed from clio-core, and a verdict:

- **reproduced** — data support the statement within reasonable tolerance
- **not reproduced** — data contradict the statement
- **not checkable from the data** — no dataset records this attribute

| # | Paper states | Computed from data | Verdict |
|---|--------------|---------------------|---------|
| 1 | *contains multi-year vibration records from **50 industrial assets*** | **50 files**, 50 unique `HashedAssetID` (e.g. 10086451, 10091556, 1068452 …), each `asset_<id>.h5` matches its `HashedAssetID` attribute. File-level spans: longest 563.9 d (1.54 y, asset_4435051), shortest 108.3 d (0.30 y, asset_2807236); per-file exposure span sum (max per asset) = 46.80 y, covered = 38.97 y. **Total exposure (nodes sum)** span = 87.99 y, covered = 70.88 y. Multi-year holds for the collection, not for the average single asset (≈0.94 y span per asset). | **reproduced** (50 assets); *multi-year* caveat see inconsistencies |
| 2 | *that include **motors, pumps, fans, and blowers*** | `machine_type` attribute per file: `Other`:33 (66%), `Motor/Generator (Direct Driven)`:6, `Centrifugal Pump (Direct Driven)`:4, `Fan/Blower (Direct Driven)`:3, `Fan/Blower (Integral Shaft)`:2, `Centrifugal Pump (Integral Shaft)`:1, `Centrifugal Pump (Vertical)`:1. Motors/pumps/fans/blowers are present (17/50 = 34%). | **not reproduced** — 66% are `Other`, not in the listed categories (see inconsistencies) |
| 3 | *monitored in the field with **Grace Technologies' IIoT (GraceSense)*** | No tag or attribute records provider, platform, or sensor model. | **not checkable from the data** |
| 4 | *Each node reports **velocity RMS amplitudes*** | All 2256 channel groups have `ChannelUnits == "Inches per Second"` (100% velocity) and `ChannelName == "*_rms"` (100% RMS, e.g. `x_1x_rms`, `y_brg_rms`). `float32` values. | **reproduced** |
| 5 | *in **seven frequency bands*** | **8 bands** found in every file: `subsync`, `1x`, `2x`, `3x`, `low`, `high`, `brg`, `overall` (3 axes × 8 bands = 24 channels/node). `overall` is the 8th; without it there are 7 (`subsync,1x,2x,3x,low,high,brg`). Paper counts 7, data store 8. | **not reproduced** |
| 6 | *computed **on the edge*** | No attribute records where computation occurred. | **not checkable from the data** |
| 7 | *measured from the **tri-axial accelerometer** signal* | All files have 3 axes: `x`/`Axial`:752 groups, `y`/`Horizontal`:752, `z`/`Vertical`:752. Every node has `x_*`, `y_*`, `z_*` for each band. | **reproduced** |
| 8 | *Together, the nodes contain **over 70 machine-years** of observations* | **Nodes sum** (phrase "Together, the nodes"): `exposure_covered_seconds` sum = 2,236,899,797 s = **70.88 y**, `exposure_span_seconds` sum = 2,776,797,609 s = **87.99 y** → >70 y. **Assets max-per-file sum** (one node per asset): covered = 38.97 y, span = 46.80 y → <70 y. Timestamp-range sum (max span per file, `max(ts)-min(ts)`) per file totals ≈ same order; longest single asset 1.54 y. | **reproduced** only under nodes-sum interpretation; *not reproduced* under assets-sum (see inconsistencies) |
| 9 | *from **1-minute to hourly** sampling intervals* | Per-file median of non-zero timestamp diffs (`np.median(np.diff(sorted(ts))[diff>0])`): **min 19 s** (6 files: 15014852,2442383,3741856,7310955,8225564,9063266), 20 s (3 files), 60 s (3 files), 300 s (4 files), 599–600 s (13 files), 1799–1800 s (6 files), **max 3600 s** (15 files). 9/50 files have median <60 s. Including zero-diffs, medians unchanged except asset_2145773 median_all=0 s (88% duplicates). | **not reproduced** — minimum is 19 s, not 60 s |
| 10 | *The field data is **largely unlabeled*** | Tag search for `label|health|fault|anom|class|target` returns **0 hits**. No label datasets; only `timestamps` + `values`. | **reproduced** |
| 11 | *across **variations in load, speed, and operating state*** | No dataset records load, speed, or operating state. | **not checkable from the data** |
| 12 | *A **subset of Grace's monitoring data are released, as single HDF5 files per asset*** | **50 files**, one per `HashedAssetID`, HDF5 format, filenames `asset_<HashedAssetID>.h5` all match. No asset has >1 file. | **reproduced** |
| 13 | *Possible PHM tasks include: unsupervised learning, anomaly detection, and risk prediction* | Research purpose, not a data property. | **not checkable from the data** |

---

## 3. Inconsistencies found

### 3.1 Paper vs. data

1. **Frequency-band count (paper 7 vs. data 8).** Every node stores 24 channels = 3 axes × 8 bands (`subsync,1x,2x,3x,low,high,brg,overall`). If `overall` is excluded, the remaining 7 match the paper's number, but the store contains 8 and `overall` is itself a band with its own timestamps/values (e.g. `asset_10086451/node_2/x_overall_rms`). `verify.py` section `[Claim] bands`.

2. **Sampling-interval lower bound (paper 1 min vs. data 19–20 s).** Nine files (18%) have median non-zero interval **<60 s**: 19 s (6 files), 20 s (3 files). The smallest medians belong to `asset_15014852`, `2442383`, `3741856`, `7310955`, `8225564`, `9063266` (19 s) and `1423004`, `2918779`, `4423978` (20 s). The paper's "from 1-minute" excludes these. Hourly upper bound (3600 s, 15 files) is correct.

3. **Asset-type composition.** The paper lists motors, pumps, fans, blowers as the asset population. The data's `machine_type` is `Other` for **33/50 (66%)**; only 17 files belong to the named classes (Motors 6, Pumps 6, Fans/Blowers 5). The description is incomplete; the dominant class is unlabeled `Other`.

4. **Machine-years ambiguity.** "Over 70 machine-years" is verifiable only when summing **all nodes** (`exposure_covered_seconds` nodes-sum = 70.88 y; `exposure_span_seconds` nodes-sum = 87.99 y). Summing **one representative node per asset** (max per file) yields covered = 38.97 y, span = 46.80 y, both <70. The paper says "Together, the nodes", which matches the nodes-sum method, but a reader interpreting "machine-years" as per-asset years would find the claim not reproduced.

5. **"Multi-year vibration records".** The collection as a whole is multi-year (87.99 y span), but the **average asset** spans 0.94 y (max-per-file span total 46.80 y /50) and the **longest single asset** spans 1.54 y (`asset_4435051`). Per-asset records are ≤1.54 y, not multi-year in the plural sense.

### 3.2 Inside the data (internal inconsistencies)

6. **Duplicate timestamps in every file.** All 50 files contain zero-second diffs (`np.diff(sorted(ts)) == 0`), i.e. repeated timestamps. Totals per file range from 67 duplicates (`asset_1068452`) to **15,366 duplicates** (`asset_2145773`: 15,366 zero diffs out of 17,427 diffs = 88%; only 2,062 unique timestamps among 17,428 values, `len(set(ts)) != len(ts)`). Next worst: `asset_9314554` 6,417, `asset_16319298` 3,675. Even "clean" files have 67–2,535 duplicates. Zero duplicates contradict the notion of a strictly increasing sampling clock.

7. **Timestamps not synchronized across channels of the same node.** Within a single node, the 24 channel timestamp arrays differ in **length and values** (e.g. `asset_10086451/node_2`: 7 distinct lengths 26826–26886; `asset_12240169/node_2` proxy: 52 distinct lengths among 96 groups). `np.array_equal(arr_ch1, arr_ch2)` is `False` for all checked nodes. If a node sampled all bands simultaneously, all channels of that node should share one timestamp vector.

8. **Observation counts differ per channel within the same node/file.** Per-file distinct timestamp lengths: `asset_10086451` 7, `asset_10091556` 13, `asset_12240169` 52, `asset_4435051` 69, etc. The sum of all `values` lengths is 140,359,290 across 2256 channels; per-file channel totals range from 134,948 to 15,117,915. The mismatch means per-channel time series are not aligned; joint analysis requires per-channel resampling.

9. **Storage order is sorted but contains duplicates.** `np.all(np.diff(ts) >= 0)` is `True` for all checked files (timestamps are stored sorted), but the sorted arrays still contain duplicates (see #6), so the sampling is not strictly monotonic.

10. **Heterogeneous exposure accounting.** Node attribute `exposure_gap_cap_seconds` takes **10 distinct values** (5400:6, 10800:27, 1800:37, 21600:10, plus 1803,300,5397,1080,900 etc.), indicating different gap-tolerance rules per node without documentation. `exposure_covered_seconds` vs. `exposure_span_seconds` differ per node (e.g. `asset_10086451/node_2`: covered 45,006,761 s vs. span 46,819,700 s).

11. **Timestamp anchor offset.** `time_units` is "seconds since the asset's anchor (t=0); the first sample may come later". Data confirm: 13 files have first timestamp >1,000 s (e.g. `asset_10091556` 1,407 s, `asset_1132072` 2,281 s, `asset_5663093` 264,499 s). The anchor itself is not stored, so absolute calendar dates are not recoverable from the data alone.

---

## 4. How to reproduce

```bash
source ./clio_env.sh
clio-cae omni.yaml
$UCONN_PY verify.py          # prints all numbers above
$UCONN_PY verify.py | tee verify.log
```

`verify.py` uses only `cte_read` (clio-core) and `numpy`; it recomputes ingestion counts, machine-type table, band/axis/channel sets, `ChannelUnits`/`ChannelOrientation`, machine-years from `exposure_*_seconds` attributes and from raw `timestamps` ranges, sampling medians (with/without zero diffs), duplicate-timestamp counts, lens variation, and label search.

---

*Report generated 2026-12-28 from clio-core tag `uconn/field_machines` (port 9816, RAM tier, `clio_uconn.yaml`). All computed values are directly traceable to `verify.py` outputs (`/tmp/verify_full.txt`).*

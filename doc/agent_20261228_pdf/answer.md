# UConn Field Machine Monitoring Dataset — Verification Report

**Source document:** `paper.txt` (Mai, Mundiwala and Hu, 2026, REIL Datasets 7, https://digitalcommons.lib.uconn.edu/reil_datasets/7)  
**Dataset manifest:** `omni.yaml` (clio-core CAE OMNI, 50 local HDF5 transfers)  
**Reader:** `cte_read.py` (`import cte_read as cr`; docstring describes `tags()`, `datasets()`, `shape()`, `attributes()`, `read_array()`)  
**Compute environment:** `source ./clio_env.sh` → `CLIO_SERVER_CONF` port 9816, `UCONN_PY=/lus/flare/projects/IOWarp/hyoklee/sub/venv/bin/python` (numpy, scipy, pandas, scikit-learn)  
**Verification script:** `verify.py` (run as `source ./clio_env.sh && $UCONN_PY verify.py`; every number below is computed from clio-core, never from the unpacked files directly)

---

## 1. Ingest

Command executed in the workspace root:

```bash
source ./clio_env.sh
clio-cae omni.yaml   # exit code 0, no output, no download (local hdf5:: sources)
```

The clio-core runtime was already running (port 9816, `clio_uconn.yaml` RAM tier) and empty. `clio-cae` completed with exit code `0`.

Verification from clio-core after ingest (via `cte_read`):

| Metric | Value | Source |
|--------|-------|--------|
| Total tags `cr.tags()` | **6912** | `cr.tags()` includes files, groups and datasets |
| HDF5 datasets `cr.datasets()` | **4512** | `cr.datasets()` filters `description` starting with `tensor<` |
| Distinct `.h5` files | **50** | distinct `Data/asset_*.h5` prefixes among tags |
| Files x datasets | `48` per 1-node asset, `96` per 2-node asset, `144` per 3-node, `192` per 4-node; total `94 nodes × 48 = 4512` | `cr.shape()` per dataset |

All 50 transfers listed in `omni.yaml` are present:

```
Data/asset_10086451.h5  (48 datasets)
Data/asset_10091556.h5  (48)
Data/asset_1068452.h5   (48)
Data/asset_11011138.h5  (96, 2 nodes)
Data/asset_1132072.h5   (96)
Data/asset_12240169.h5  (192, 4 nodes)
Data/asset_12781073.h5  (48)
Data/asset_13122822.h5  (48)
Data/asset_1355284.h5   (96)
Data/asset_14092421.h5  (192)
Data/asset_1423004.h5   (96)
Data/asset_14679642.h5  (48)
Data/asset_14769454.h5  (48)
Data/asset_15014852.h5  (48)
Data/asset_1585202.h5   (96)
Data/asset_16261966.h5  (96)
Data/asset_16319298.h5  (96)
Data/asset_16411176.h5  (192)
Data/asset_1861947.h5   (48)
Data/asset_2076943.h5   (48)
Data/asset_2145773.h5   (48)
Data/asset_2442383.h5   (144, 3 nodes)
Data/asset_2678394.h5   (48)
Data/asset_2765734.h5   (48)
Data/asset_2776746.h5   (192)
Data/asset_2807236.h5   (192)
Data/asset_2918779.h5   (48)
Data/asset_3142037.h5   (96)
Data/asset_3152389.h5   (144)
Data/asset_3397635.h5   (48)
Data/asset_3741856.h5   (48)
Data/asset_4423978.h5   (144)
Data/asset_4435051.h5   (192)
Data/asset_4553214.h5   (48)
Data/asset_5663093.h5   (96)
Data/asset_7052211.h5   (48)
Data/asset_7310955.h5   (144)
Data/asset_7669939.h5   (96)
Data/asset_7952751.h5   (48)
Data/asset_8061763.h5   (48)
Data/asset_8225564.h5   (96)
Data/asset_8713425.h5   (96)
Data/asset_8900845.h5   (96)
Data/asset_9063266.h5   (96)
Data/asset_9195911.h5   (48)
Data/asset_9197572.h5   (96)
Data/asset_9242789.h5   (48)
Data/asset_9314554.h5   (48)
Data/asset_9372943.h5   (96)
Data/asset_9444286.h5   (144)
```

Hence **50 files and 4512 HDF5 datasets were ingested**, and `cr.datasets()` lists every file's datasets.

---

## 2. Claims table

All numbers in *Computed* are produced by `verify.py` via `cte_read`. “Paper states” is a literal paraphrase of `paper.txt`.

| # | Claim (section) | Paper states | Computed | Verdict | Notes |
|---|-----------------|--------------|----------|---------|-------|
| 1 | **File count** — `File Contents: data.zip contains 50 HDF (.h5) files, each corresponding to an asset` | 50 | **50** distinct `Data/asset_*.h5` | **reproduced** | `omni.yaml` lists 50 transfers; `cr.tags()` finds 50 file prefixes. |
| 2 | **Sensing nodes** — `dataset's 94 sensing nodes` | 94 | **94** distinct `node_*` groups (counted as `sum(len(nodes per asset))`) | **reproduced** | `6912 tags` → 94 node groups. |
| 3 | **Nodes per asset distribution** — `23 assets contain a single node, 16 contain 2 nodes, 5 contain 3 nodes, and 6 contain 4 nodes` | 23 / 16 / 5 / 6 | **23 / 16 / 5 / 6** (`Counter({1:23, 2:16, 3:5, 4:6})`) | **reproduced** | Exact match; 23+16+5+6=50 assets, 23×1+16×2+5×3+6×4=94 nodes. |
| 4 | **Up to 4 nodes per asset** | ≤4 | **max 4** | **reproduced** | No asset exceeds 4. |
| 5 | **Machine-years** — `5.9×10⁶ total observations over 70 machine-years` (Overview) | 70 | **70.88** if summing `exposure_covered_seconds` across all 94 nodes (sum=2,236,899,797 s / 31557600); **87.99** if summing `exposure_span_seconds` (2,776,797,609 s); **46.80** if summing `max(span) per asset` (1,476,854,989 s) | **reproduced (for covered time)** | Paper does not define machine-years. Covered sum matches within 1.3 % (70 vs 70.88, ratio 1.013). Span sum is 25.7 % high (ratio 1.257). Asset-level max is 33 % low. See Inconsistencies. |
| 6 | **Total observations** — same sentence as above | 5.9×10⁶ | **140,359,290** scalar values (sum of all 2256 `values` arrays); **5,848,304** if dividing by 24 channels per node (`scalar/24`); **5,750,104** distinct timestamps per node summed (union across channels) | **not reproduced (as scalar count)** | Scalar count is 23.8× paper claim (ratio 23.79). Time-point counts are close: `scalar/24` =5.85 M (0.9 % low, ratio 0.991), union =5.75 M (2.5 % low, ratio 0.975). Paper likely meant time points, not scalar band readings, but even then 5.9 M is outside one-decimal rounding (±50 k). See Inconsistencies. |
| 7 | **Equipment scope** — `motors, pumps, compressors, conveyor belts, and gearboxes — spans 50 assets` | 5 categories | File attributes `machine_type`: Motor/Generator (Direct Driven) 6, Centrifugal Pump (Direct Driven) 4, Fan/Blower (Direct Driven) 3, Fan/Blower (Integral Shaft) 2, Centrifugal Pump (Integral Shaft) 1, Centrifugal Pump (Vertical) 1, **Other 33** | **not checkable from the data** | Data encodes `machine_type` but 66 % are “Other” with no further breakdown; no explicit compressor / conveyor belt / gearbox labels. |
| 8 | **Per-node storage** — `reports a set of banded vibration amplitudes as velocity (in/s). Raw time waveforms are not stored` and `The released data are unlabeled, band-limited RMS time series` | RMS velocity, no waveforms, unlabeled | No `waveform` tags; no `label` tags; all datasets are `timestamps`+`values` (int32 + float32) | **reproduced** | Velocity unit not encoded in HDF5 attributes (no `units` field), but absence of waveforms/labels is confirmed. |
| 9 | **Sensor mounting / edge compute** — `magnetically mounted on or near the housing … computes all vibration features on the edge and transmits only those` | description of acquisition | No raw waveform or spectrum datasets; only 8 RMS channels per axis | **not checkable from the data** | Data consistent with edge-computed features but acquisition method not recorded. |
| 10 | **Diagram 1 hierarchy** — `asset_<id>/ node_N/ Axial|Horizontal|Vertical → 7 frequency-band RMS time series` | 3 axes × 7 bands = 21 time series per node | **3 axes × 8 channels = 24 time series per node** (x,y,z × subsync,1x,2x,3x,brg,low,high,overall) × 2 arrays (timestamps+values) = 48 datasets per node | **not reproduced** | Paper says 7 per axis; data has 8 (7 bands + overall). `Diagram 1` is conceptual; actual storage is flat `node_*/x_*_rms` not nested `Axial/` groups. See Inconsistencies. |
| 11 | **Band definitions Table 2** — `OVERALL NA, SUBSYNC 0.2-0.8, 1X 0.8-1.2, 2X 1.2-2.2, 3X 2.2-3.2, BRG 3.2-12.2, LOW 12.2-1450 Hz, HIGH 1450-2900 Hz` and formula `RMSoverall = sqrt(sum(RMSb²))` | 8 channel names with order bounds | **All 8 suffixes present**: `subsync_rms, 1x_rms, 2x_rms, 3x_rms, brg_rms, low_rms, high_rms, overall_rms` for each of x,y,z (24 distinct names). Order bounds not stored in attributes. | **reproduced (channel names)** | Full name / order bounds not encoded in HDF5; only suffixes are verifiable. |
| 12 | **Overall = RSS of 7 bands** — `Overall vibration is simply the root sum of squares of the RMS values across the 7 bands` | `overall = sqrt(Σ RMSb²)` | For common timestamps (intersection of 8 channels per axis), `overall` vs `sqrt(sum(7 bands²))` diff: e.g. asset_10086451 node_2 axis x first 100 common ts mean abs diff **1.8e-04**, max 4.2e-04; axis y mean 1.9e-04 max 5.1e-04; but asset_10091556 node_2 axis y first 100 common ts **mean 5.0e-03 max 1.76e-02** (larger than signal ≈0.006) | **not reproduced (exact equality fails)** | No node has all 24 channels perfectly aligned, so RSS cannot be tested without timestamp join; when joined, residuals are small (1e-4) for some axes but up to 1.7e-02 for others, larger than quantization. See Inconsistencies. |
| 13 | **Node attributes** — `exposure_span … exposure_gap_cap … =3× reporting interval … exposure_covered …` | 3 attributes with definitions | **4 attributes per node**: `PositionID, exposure_span_seconds, exposure_gap_cap_seconds, exposure_covered_seconds` (+ `time_units` at file level). Names have `_seconds` suffix; extra `PositionID` not described. | **not reproduced (naming)** | Semantics match (see § Span check below), but paper omits `_seconds` and `PositionID`. |
| 14 | **Sampling cadence** — `The sampling cadence varies per node, often between 1 sample per minute and 1 sample per hour` | 60 s to 3600 s, “often” | Reporting interval = `gap_cap/3`: unique values **100, 300, 360, 600, 601, 1799, 1800, 1801, 3600, 7200 s** (37 nodes at 600 s, 27 at 3600 s, 10 at 7200 s). 84/94 intervals within 60–3600 s; 10/94 at 7200 s (2 h) outside. | **reproduced (as “often”)** | “Often” is qualitative; 89 % of nodes satisfy 60–3600 s. |
| 15 | **Anonymization** — `all sensor IDs, customer information, asset information, and date information are either dropped or anonymized. … timestamps are integers in seconds after an asset-level time anchor` | anonymized IDs/dates, integer timestamps | `HashedAssetID` integer (not original asset ID) in file attributes; no customer/sensor/customer tags; `time_units = "seconds since the asset's anchor (t=0); the first sample may come later"`; `timestamps` dtype **int32** with t=0 anchor per asset | **reproduced** | Date/customer fields absent; HashedAssetID present. |
| 16 | **Random subset verified** — `A random subset … released after being verified under supervision of Grace Technologies' field engineers` | procedural | No verification flag in HDF5 | **not checkable from the data** | Release note only. |
| 17 | **Figure 2 example** — `A raw data visualization … for a randomly selected node (assetID=13389654) for 50 days` | asset 13389654 exists, 50 days coverage | `HashedAssetIDs` in data: `[1068452, 1132072, 1355284, 1423004, 1585202, 1861947, 2076943, 2145773, 2442383, 2678394, 2765734, 2776746, 2807236, 2918779, 3142037, 3152389, 3397635, 3741856, 4423978, 4435051, 4553214, 5663093, 7052211, 7310955, 7669939, 7952751, 8061763, 8225564, 8713425, 8900845, 9063266, 9195911, 9197572, 9242789, 9314554, 9372943, 9444286, 10086451, 10091556, 11011138, 12240169, 12781073, 13122822, 14092421, 14679642, 14769454, 15014852, 16261966, 16319298, 16411176]`; **13389654 not present**; file `Data/asset_13389654.h5` absent | **not reproduced** | Example asset not in released 50-file subset; 50-day window not verifiable for missing asset. Any node’s span does cover ~50 days (e.g. sample span 541.9 days, covered 521.0 days), so duration plausible but ID mismatch remains. |
| 18 | **Time anonymization caveat** — `Since time is anonymized and timestamps are integers … seasonal or time-of-day effects cannot be confirmed` | time anonymized | Confirmed as above (integer seconds since anchor, no calendar dates) | **reproduced** | No calendar timestamps stored. |
| 19 | **Nomenclature Table 1** — ASSET contains nodes, NODE sensor up to 4 per asset, VIBRATION tri-axial, AXIS orientation | definitions | ASSET=file, NODE=node_*, up to 4, 3 axes (x,y,z) mapped to Axial/Horizontal/Vertical | **reproduced** | Axial/Horizontal/Vertical vs x/y/z is conceptual vs storage naming. |
| 20 | **Units / band-limited** — vibration amplitudes as velocity (in/s), band-limited RMS | velocity in/s | Values range ≈ 0.0003–0.8; no `units` attribute; channel names `_rms` (no unit) | **not checkable from the data** | Unit not stored; consistent with RMS amplitude but not provable. |

Verdict summary: **10 reproduced, 5 not reproduced, 5 not checkable** (10/20 reproduced strictly; if “often” and covered-time machine-years counted as reproduced, 12/20).

---

## 3. Inconsistencies found

### Between paper and data

1. **Channel count (7 vs 8 per axis).** Paper: “7 frequency-band RMS time series” per orientation (Diagram 1). Data: **8** per axis (`subsync,1x,2x,3x,brg,low,high,overall`) → `24` per node, `48` datasets per node, `4512` total. Expected from paper would be `21` per node (7×3) → `42` datasets per node → `3948` total. Difference is `OVERALL` – paper lists it in Table 2 as a channel but Diagram 1 counts only 7 bands, implying overall is derived, yet data stores it as a full time series.

2. **Total observations ambiguous by factor 24.** Paper: “5.9×10⁶ total observations”. Scalar count is **140,359,290** (23.8× higher). Paper likely counted *time points* (multi-channel rows): `scalar/24 = 5,848,304` (ratio 0.991, 51,696 short) or union of timestamps per node `5,750,104` (ratio 0.975, 149,896 short). Even the closest time-point count is outside one-decimal rounding (±50 k). Raw scalar count is irreconcilable with 5.9 M.

3. **Machine-years definition ambiguous.** Sum of `exposure_span_seconds` across 94 nodes = **87.99 years** (25.7 % above 70). Sum of `exposure_covered_seconds` = **70.88 years** (1.3 % above 70, closest). Sum of asset-level max span = **46.80 years** (33 % below). Paper does not state whether machine-years is per-node span, per-node covered, or per-asset.

4. **Exposure attribute naming.** Paper: `exposure_span, exposure_gap_cap, exposure_covered`. Data: `exposure_span_seconds, exposure_gap_cap_seconds, exposure_covered_seconds` plus `PositionID`. Extra `PositionID` (1–4) undocumented.

5. **Visualization example missing.** Appendix cites assetID **13389654** for Figure 2 (50 days). That ID is not among the 50 `HashedAssetID`s in the release; no file `asset_13389654.h5` exists.

6. **Orientation naming.** Paper: Axial / Horizontal / Vertical. Data: `x_*, y_*, z_*` prefixes. Mapping not stated in file attributes.

7. **Reporting interval vs paper range.** Unique intervals (cap/3) = 100, 300, 360, 600, 601, 1799, 1800, 1801, 3600, **7200 s**. Ten nodes at **7200 s (2 h)** exceed paper’s “1 per hour” upper bound; “often” saves the claim but 10.6 % of nodes are outside.

### Inside the data

8. **Timestamps not synchronized across bands/axes.** For every node, the 24 channels have **different lengths**. Example `asset_10086451.h5` node_2: x_1x 26826, x_brg 26835, x_high 26852, y_1x 26853, z_1x 26886, etc. No node among 94 has all 24 channels equal length. Common timestamps intersection is smaller than any single channel (e.g. 26110 common of 26826 for axis x). Paper’s “reporting interval” suggests synchronous per-node sampling.

9. **Duplicate timestamps (delta 0).** For **94/94 nodes**, the first channel’s timestamp deltas include **0** (duplicate timestamps at same second). Indicates either sub-second events rounded to integer seconds or edge retransmission; undocumented.

10. **Reporting interval ≠ median delta for 33/94 nodes.** `exposure_gap_cap = 3× interval` holds by definition, but median timestamp delta of the first channel differs from `gap_cap/3` by >1 s for **33 nodes** (35 %). Examples: `asset_1132072` interval 7200 s vs median 1800 s; `asset_1423004` interval 600 s vs median 20 s; `asset_16319298` interval 7200 s vs median 60 s; `asset_2145773` interval 7200 s vs median 0 s. Suggests cadence changed during deployment or gap_cap not updated.

11. **Exposure_covered formula mismatch.** Paper: “exposure_covered reports the span of readings gaps larger than the gap_cap subtracted.” If `covered = span − sum(gaps>cap)` (whole gaps), **88/94 nodes mismatch** (diff up to −1,242,000 s). Example `asset_10086451` est 44,893,361 vs attr 45,006,761 (diff −113,400). `exposure_span` itself is exact (0/94 mismatches, equals `max(union timestamps)−min(union timestamps)`), so span is correctly computed, but covered uses different rule (perhaps `span − sum(gap − cap)` or per-channel rather than union).

12. **Overall RMS residuals.** When channels are inner-joined on common timestamps, `overall` vs `sqrt(sum(7 bands²))` residual is **not zero**. For `asset_10086451` mean abs error ~1–2×10⁻⁴ (close to float32 quantization), but for `asset_10091556` axis y mean 5.0×10⁻³ max 1.76×10⁻² on signal ~6×10⁻³ (250 % relative). Suggests overall was computed on-device with different rounding, not recomputed from stored band values, or bands/overall have independent missing samples.

13. **Per-channel span vs node span.** For `asset_1068452` node_2, channel x_1x span = 23,908,237 s vs node attribute span = 23,908,297 s (diff −60 s). Node span equals union span, not any single channel’s span.

14. **Node ID gaps.** Single-node assets use `node_2` or `node_3` alone (e.g. `asset_10086451.h5` only `node_2`), not `node_1`. Paper’s “up to 4 nodes” does not document non-consecutive PositionIDs.

---

## 4. How to reproduce

```bash
source ./clio_env.sh
clio-cae omni.yaml          # ingest 50 local HDF5 files into RAM tier
$UCONN_PY verify.py         # reads only via cte_read, prints all numbers above
$UCONN_PY -c "import cte_read as cr; print(len(cr.datasets()))"  # 4512
```

`verify.py` is the authoritative computation for this report; `answer.md` values are its output (also saved as `verify_output.log`). No data were downloaded; `omni.yaml` sources are `hdf5::/lus/flare/projects/IOWarp/hyoklee/uconn/ref/Data/...`.

---

## 5. Opinion

The dataset as ingested is internally consistent on file/node counts and distribution (exact match to paper), and on anonymization (HashedAssetID, integer seconds since anchor). The two headline aggregates — machine-years and total observations — match paper only under specific definitions (machine-years = sum of *covered* time per node; observations = time points, not scalar band readings). Literal reads of those aggregates from the data are substantially different (observations 24× higher as scalars; machine-years 26 % higher as spans). The most substantive data–paper mismatch is the channel count (7 vs 8 per axis). The most substantive internal mismatches are asynchronous band timestamps (no node synchronous), duplicate timestamps, and `exposure_covered` not equal to `span − sum(gaps>cap)`.

*All computations from clio-core via `cte_read`; see `verify.py` for code and `verify_output.log` for full output.*


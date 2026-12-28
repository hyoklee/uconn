# Concept: paper vs data

Claims of the [abstract](../doc/abstract.txt) and of the
[PDF](../doc/uconn.pdf) (v1.0, five pages). Computed on 2026-12-28 from
clio-core with [check_claims.py](../src/ref/check_claims.py); numbers are in
[claims.json](../bench/uconn/results/claims.json) (`summary` unless noted).

## Abstract

| # | Claim (abstract) | Computed | Verdict |
|---|---|---|---|
| 1 | 50 industrial assets | 50 files, 50 assets, 94 nodes | reproduced |
| 2 | motors, pumps, fans and blowers | 6 motor/generator, 6 pump, 5 fan/blower; **33 are "Other"** | reproduced for the 17 assets with a type; not checkable for 33 |
| 3 | one HDF5 file per asset | 50 files, each with its own asset ID | reproduced |
| 4 | velocity RMS in seven frequency bands | low, subsync, 1x, 2x, 3x, brg, high, plus `overall`; inches per second | reproduced |
| 5 | tri-axial | x, y, z in all 94 nodes, with three distinct orientations | reproduced |
| 6 | over 70 machine-years | 70.88 summed over **nodes**; 39.31 per asset | reproduced as node-years; not reproduced as machine-years |
| 7 | 1-minute to hourly sampling | median step per node 19 s to 3,600 s; 20 of 94 nodes at 19 or 20 s | upper end reproduced; lower end not reproduced |
| 8 | multi-year records | longest asset record **1.54 years**; median 0.94; 24 of 50 over one year, none over two | not reproduced |
| 9 | largely unlabeled | no label, event or fault field in any file | reproduced |

"Across variations in load, speed, and operating state" is not checkable: the
files hold no load, speed or state channel.

## PDF

Numbers are in `summary.pdf`.

| # | Claim (PDF) | Computed | Verdict |
|---|---|---|---|
| 10 | 94 nodes; 23, 16, 5 and 6 assets with 1, 2, 3 and 4 nodes | the same | reproduced |
| 11 | 5.9 million total observations | 5.87 million, counting each node's longest channel; 5.85 million for the mean channel; 5.75 million distinct node times | reproduced |
| 12 | over 70 machine-years | as claim 6; the PDF does not define the term | reproduced as node-years only |
| 13 | motors, pumps, compressors, conveyor belts and gearboxes | no file names a compressor, conveyor or gearbox; 33 are "Other". The abstract lists fans and blowers instead | motors and pumps reproduced; the rest not checkable |
| 14 | cadence "often between" 1 per minute and 1 per hour | median step in that range for 74 of 94 nodes | reproduced; the PDF does not mention the 19 to 20 s nodes |
| 15 | `exposure_span` runs from first to last reading | exact for 94 of 94 nodes | reproduced |
| 16 | `exposure_gap_cap` is 3 times the reporting interval | 3 times the median step for 61 of 94 nodes; up to 360 times for the rest. The interval itself is not stored | reproduced for 61; not checkable for 33 |
| 17 | `exposure_covered` is the span with gaps over the cap subtracted | the files keep one cap's length of each such gap (93 of 94 nodes); subtracting whole gaps matches 6 | not reproduced as worded; small effect (70.88 against 70.12 years) |
| 18 | overall is the root sum of squares of the 7 bands | within 1% for 69% and within 5% for 97% of 16.2 million unambiguous samples | approximate in most nodes; fails in two (below); cause not known |
| 19 | timestamps are integer seconds after an asset-level anchor | int32, no calendar dates | reproduced |
| 20 | Figure 2 shows asset 13389654 | **no such asset in the zip** | not reproduced |

Claim 18 uses only times that all eight channels share and that repeat in none
of them, with a band total above 0.005 in/s.

The PDF does not repeat "multi-year". It gives the band limits: orders of shaft
speed for subsync (0.2-0.8), 1x (0.8-1.2), 2x (1.2-2.2), 3x (2.2-3.2) and brg
(3.2-12.2), then low (12.2 orders to 1,450 Hz) and high (1,450 to 2,900 Hz).

### Claim 18: two nodes break the formula

From [check_overall.py](../src/ref/check_overall.py)
([overall.json](../bench/uconn/results/overall.json)):

- `asset_2076943/node_2`: 49% of samples are off by over 5%, and in 4,390 of
  28,768 (15%) `overall` is below a single one of its bands, which a root sum of
  squares cannot be. The worst cases are dominated by the `low` band.
- `asset_10091556/node_2`: 42% are off by over 5%.
- Five more nodes are off by over 5% in 11 to 14% of samples. Only 10 samples
  outside `asset_2076943` fall below a band.

Recompute `overall` from the bands, or leave these two nodes out.

## Claim 6: how 70 comes about

A node's record is the union of its 24 channels' timestamps, with each gap
capped at the node's `exposure_gap_cap_seconds`. This gives the files' own
`exposure_covered_seconds` for 93 of 94 nodes (the other differs by 600 s).

| Definition | Years |
|---|---|
| per node, gaps capped | 70.88 |
| per node, gaps over the cap left out | 70.12 |
| per node, first to last sample | 87.99 |
| per asset, time covered by at least one node | 39.31 |
| per asset, first to last sample | 46.81 |

27 of the 50 assets have two to four nodes, so summing nodes counts the same
machine time more than once. The abstract says "together, the nodes contain",
which fits node-years, but "machine-years" does not.

A separate calculation straight from the HDF5 files with h5py gave the same
70.88 and 39.31 years, and 1.54 years as the latest sample counted from t=0.

## Traps in the data

- **Repeated timestamps** in every node: 3,701,704 of 140,359,290 values
  (2.6%). 74% of them repeat the previous value too; the rest differ. In
  `asset_2145773/node_2`, 88% are repeats, mostly with different values:
  about 17,400 samples per channel at only 2,061 to 2,112 distinct times.
- **An axis letter is not a direction.** x/y/z is axial/horizontal/vertical in 52
  of 94 nodes only. Use each channel's `ChannelOrientation`.
- **Channels of a node differ in length** in all 94 nodes. Align them by
  timestamp, not by index.
- **Mixed sampling rates.** The 19 to 20 s nodes also have steps of 60 s and
  600 s, so one nominal rate does not describe them.
- **Gaps** of up to 128 days.
- No NaN, negative or zero value, and no timestamp goes backwards.
- `overall` is close to the root sum of squares of the seven bands (median
  ratio per node 0.95 to 1.03).

## clio-agent's check of the abstract

muse-spark-bf16 on Tara (2026-12-28, 1,288 s) ingested the files itself and
wrote [answer.md](../doc/agent_20261228/answer.md) and
[verify.py](../doc/agent_20261228/verify.py). Its ingest matched the files in
full ([compare_cte.py](../src/ref/compare_cte.py)), and its script ran again
with the same numbers. It had the abstract, not the PDF. It could have read this
repo, so it is not a blind check.

- **Agrees:** 50 assets, 94 nodes, 70.88 node-years, a longest record of 1.54
  years, median steps from 19 s, repeated timestamps, unequal channels, no labels.
- **Stricter on claims 2 and 4:** it says "not reproduced" because 33 assets are
  "Other" and because `overall` is an eighth value. This wiki keeps "reproduced":
  the abstract says "include", and `overall` is the total, not a band.
- **Per-asset years:** 38.97, from the longest-covered node of each asset. The
  39.31 above counts time covered by any node. Both are far below 70.
- **Wrong:** it equates x/y/z with axial/horizontal/vertical, from totals that
  happen to be equal (752 each).

## clio-agent's check of the PDF

Same model and cluster (2026-12-28, 1,750 s):
[answer.md](../doc/agent_20261228_pdf/answer.md),
[verify.py](../doc/agent_20261228_pdf/verify.py). Its ingest matched the files in
full and its script ran again without error. Its session log names no file of
this repo, so there is no sign that it saw these results.

- **Agrees:** nodes per asset, 70.88 node-years, Figure 2's asset missing,
  `exposure_span` exact, the `exposure_covered` wording (88 of 94 nodes differ),
  the gap cap (33 nodes differ), and `overall` not exact.
- **Found first:** the large `overall` error in `asset_10091556`, which led to the
  section on claim 18.
- **Stricter:** "not reproduced" for 5.9 million observations (it did not try the
  longest channel, 5.87 million), for the eighth channel in Diagram 1, and for
  attribute names that end in `_seconds`.
- **Wrong:** it says the files store no unit and no axis orientation. Each
  channel has `ChannelUnits` and `ChannelOrientation`. Its closing tally (10, 5,
  5) does not match its own table (11, 5, 4).
- **Different basis:** it judged the cadence claim from the gap cap divided by 3,
  not from the time steps, so its verdict does not show the 19 to 20 s nodes.

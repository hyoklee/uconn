# Concept: paper vs data

The PDF is still missing, so these are the claims of the
[abstract](../doc/abstract.txt) only. Computed on 2026-12-28 from clio-core with
[check_claims.py](../src/ref/check_claims.py); numbers are in
[claims.json](../bench/uconn/results/claims.json) (`summary` unless noted).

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

## clio-agent's check

muse-spark-bf16 on Tara (2026-12-28, 1,288 s) ingested the files itself and
wrote [answer.md](../doc/agent_20261228/answer.md) and
[verify.py](../doc/agent_20261228/verify.py). Its ingest matched the files in
full ([compare_cte.py](../src/ref/compare_cte.py)), and its script ran again
with the same numbers. It could have read this repo, so it is not a blind check.

- **Agrees:** 50 assets, 94 nodes, 70.88 node-years, a longest record of 1.54
  years, median steps from 19 s, repeated timestamps, unequal channels, no labels.
- **Stricter on claims 2 and 4:** it says "not reproduced" because 33 assets are
  "Other" and because `overall` is an eighth value. This wiki keeps "reproduced":
  the abstract says "include", and `overall` is the total, not a band.
- **Per-asset years:** 38.97, from the longest-covered node of each asset. The
  39.31 above counts time covered by any node. Both are far below 70.
- **Wrong:** it equates x/y/z with axial/horizontal/vertical, from totals that
  happen to be equal (752 each).

# Source: REIL Datasets 7 (UConn Digital Commons)

**Origin.** https://digitalcommons.lib.uconn.edu/reil_datasets/7/ — Mai, Thanh;
Mundiwala, Mohammad; and Hu, Chao, "UConn Field Machine Monitoring Dataset"
(2026). Online 2026-12-07. The abstract is in [doc/abstract.txt](../doc/abstract.txt).

| File | Listed size | State |
|---|---|---|
| `Dataset.zip` | 423,017 kB | ingested on 2026-12-28 |
| main PDF (`article=1005`) | 799 KB | [doc/uconn.pdf](../doc/uconn.pdf), added by the owner; read |
| `LICENSE.txt` | 18 kB | [doc/LICENSE.txt](../doc/LICENSE.txt): CC BY 4.0, also stated in the PDF |

**Provenance.** `Dataset.zip` came from a Gofile share supplied by the repo's
owner, not from UConn directly. It is 433,170,370 bytes, which fits the listed
size. UConn publishes no checksum on the page, so a match with the original is
not proven. SHA-256 in [sha256.txt](../bench/uconn/results/sha256.txt).

**Access.** UConn's file links answer automated clients with HTTP 403 and
`cf-mitigated: challenge`, a Cloudflare browser check (2026-12-27).

**Content.** 50 files `Data/asset_<id>.h5` (plus macOS `__MACOSX` entries, not
ingested), 1,122,874,320 bytes of values in 4,512 HDF5 datasets.

- File attributes: `HashedAssetID`, `machine_type`, `time_units` (seconds since
  the asset's anchor, t=0; no calendar dates).
- `node_<1..4>`: 1 to 4 per asset, 94 in all. Attributes: `PositionID` and
  `exposure_{covered,span,gap_cap}_seconds`.
- `node_N/<x|y|z>_<band>_rms`: 24 channels per node, with the orientation
  (axial, horizontal, vertical), which differs between nodes for the same axis.
  Units: inches per second.
- Each channel: `timestamps` (int32) and `values` (float32).

Full list: `bench/uconn/results/inventory.json`, written by `stage.sh` and not
committed (1 MB, regenerable).

**Related paper.** The record names none. Web, arXiv and Crossref searches
found no separate paper (2026-12-27), so the main PDF, a dataset
description, is taken as the paper.

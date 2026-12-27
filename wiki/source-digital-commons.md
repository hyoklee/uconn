# Source: REIL Datasets 7 (UConn Digital Commons)

**Origin.** https://digitalcommons.lib.uconn.edu/reil_datasets/7/ — Mai, Thanh;
Mundiwala, Mohammad; and Hu, Chao, "UConn Field Machine Monitoring Dataset"
(2026). Online 2026-12-07. Page read on 2026-12-27.

| File | Listed size | State |
|---|---|---|
| main PDF (`article=1005`) | 799 KB | not downloaded, not read |
| `Dataset.zip` | 423,017 kB | not downloaded |
| `LICENSE.txt` | 18 kB | not downloaded; the licence is unknown to this wiki |

**Access.** The landing page loads, but every file link answered with HTTP 403
and `cf-mitigated: challenge`: a Cloudflare browser check. CAE's https source
uses curl, so it cannot fetch them either. No mirror was found on GitHub,
Hugging Face, Zenodo or the lab's site (2026-12-27).

**Staging.** Download the three files in a browser into one directory, then run
[`bench/uconn/stage.sh <dir>`](../bench/uconn/stage.sh). It unpacks the zip,
copies the PDF to `doc/uconn.pdf`, and writes the SHA-256 sums, the OMNI file
and the HDF5 inventory.

**Related paper.** The record names none in its page text. Web, arXiv and
Crossref searches found no separate paper, so the main PDF is taken as the
paper until someone who has read it says otherwise.

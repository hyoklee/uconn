# Overview

The UConn Field Machine Monitoring Dataset holds multi-year vibration records
from industrial motors, pumps, fans and blowers, monitored in the field with
Grace Technologies' GraceSense nodes. Each node reports velocity RMS in seven
frequency bands from a tri-axial accelerometer
([record](source-digital-commons.md)).

**State on 2026-12-28.** The dataset is in clio-core, identical to the files
([ingest](concept-cae-local-hdf5-ingest.md)), and the claims of the abstract
and the PDF are checked ([Paper vs data](concept-paper-vs-data.md)). Most hold. Three need care:

- "Over 70 machine-years" is 70.9 **node**-years; per machine it is 39.3.
- "Multi-year": the longest record is 1.54 years, the median 0.94.
- "1-minute to hourly": 20 of 94 nodes have a median step of 19 or 20 s.

The [PDF](../doc/uconn.pdf) defines none of these terms. Its own claims mostly
hold too, but its Figure 2 shows an asset (13389654) that is not in the zip.

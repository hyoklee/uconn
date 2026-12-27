# Concept: paper vs data

The paper has not been read. These claims come only from the abstract on the
[record's page](source-digital-commons.md). Add the PDF's claims once
`doc/uconn.pdf` is there.

| # | Claim (abstract) | How to check | Verdict |
|---|---|---|---|
| 1 | 50 industrial assets | count the HDF5 files | pending |
| 2 | motors, pumps, fans and blowers | asset type, if the files record it | pending |
| 3 | one HDF5 file per asset | file list against asset identifiers | pending |
| 4 | velocity RMS in seven frequency bands | band dimension or columns | pending |
| 5 | tri-axial | axis dimension or columns | pending |
| 6 | over 70 machine-years together | sum of the records' time spans, with and without gaps | pending |
| 7 | 1-minute to hourly sampling | median and range of the time steps per node | pending |
| 8 | multi-year records | time span per asset | pending |
| 9 | largely unlabeled | which files carry labels or event notes | pending |

Claim 6 depends on its definition: per node or per asset, and whether gaps
count. Report each variant.

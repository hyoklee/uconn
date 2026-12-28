#!/usr/bin/env python3
"""Per node: does `overall` equal the root sum of squares (RSS) of the 7 bands?

usage: PYTHONPATH=bench/uconn:$PYTHONPATH check_overall.py > bench/uconn/results/overall.json
(after `source bench/uconn/clio_env.sh` and the ingest). Per axis, uses only
the times that all 8 channels share and that repeat in none of them.
below_a_band counts samples whose overall is over 1% less than the largest
single band, which an RSS can never be.
"""
import json
import sys

import cte_read as cr
import numpy as np

BANDS = ["low", "subsync", "1x", "2x", "3x", "brg", "high"]
nodes = {}
for t in cr.datasets():
    if t.endswith("/x_overall_rms/values"):
        node = t[: -len("/x_overall_rms/values")]
        ratio, below = [], 0
        for ax in "xyz":
            s = {}
            for b in BANDS + ["overall"]:
                ts, v = (cr.read_array(f"{node}/{ax}_{b}_rms/{w}") for w in ("timestamps", "values"))
                u, k, c = np.unique(ts, return_index=True, return_counts=True)
                s[b] = (u[c == 1], v[k[c == 1]].astype(float))
            common = s["overall"][0]
            for b in BANDS:
                common = np.intersect1d(common, s[b][0], assume_unique=True)
            g = {b: v[np.searchsorted(u, common)] for b, (u, v) in s.items()}
            ratio.append(g["overall"] / np.sqrt(sum(g[b] ** 2 for b in BANDS)))
            below += int((g["overall"] < 0.99 * np.max([g[b] for b in BANDS], axis=0)).sum())
        q = np.concatenate(ratio)
        nodes[node[len(cr.PREFIX) + 1:]] = {
            "samples": int(q.size), "off_by_over_5pct": float((abs(q - 1) > 0.05).mean()), "below_a_band": below,
            "ratio_p01_p50_p99": [float(x) for x in np.percentile(q, [1, 50, 99])]}
worst = sorted(nodes, key=lambda n: -nodes[n]["off_by_over_5pct"])
json.dump({"samples": sum(r["samples"] for r in nodes.values()),
           "below_a_band": sum(r["below_a_band"] for r in nodes.values()),
           "nodes_below_a_band": {n: nodes[n]["below_a_band"] for n in worst if nodes[n]["below_a_band"]},
           "nodes_over_10pct_off": {n: nodes[n]["off_by_over_5pct"] for n in worst if nodes[n]["off_by_over_5pct"] > 0.1},
           "nodes": nodes}, sys.stdout, indent=1)

#!/usr/bin/env python3
"""Compute the numbers behind the claims of the abstract and the PDF, from clio-core only.

usage: PYTHONPATH=bench/uconn:$PYTHONPATH check_claims.py > bench/uconn/results/claims.json
(after `source bench/uconn/clio_env.sh` and the ingest).
"""
import json
import re
import sys
from collections import Counter, defaultdict

import cte_read as cr
import numpy as np

YEAR = 365.25 * 86400
BANDS = ["low", "subsync", "1x", "2x", "3x", "brg", "high"]
attrs = lambda *path: cr.attributes("/".join((cr.PREFIX,) + path))
pat = re.compile(re.escape(cr.PREFIX) + r"/(.+\.h5)/(node_\d+)/([xyz])_(\w+)_rms/(timestamps|values)")
tree = defaultdict(lambda: defaultdict(dict))
other = []
for t in cr.datasets():
    m = pat.fullmatch(t)
    if m:
        f, n, ax, band, what = m.groups()
        tree[(f, n)][(ax, band)][what] = t
    else:
        other.append(t)

nodes, by_asset = [], defaultdict(list)
for (f, n), ch in sorted(tree.items()):
    r = {"file": f, "node": n, "channels": len(ch), "values": 0, "length_mismatch": 0, "nan": 0, "negative": 0,
         "zero": 0, "max": 0.0, "backward_steps": 0, "repeated": 0, "repeated_same_value": 0}
    series, sizes = {}, []
    for key, w in sorted(ch.items()):
        ts, v = cr.read_array(w["timestamps"]).astype(np.int64), cr.read_array(w["values"])
        r["length_mismatch"] += len(ts) != len(v)
        dt = np.diff(ts)
        r["backward_steps"] += int(np.count_nonzero(dt < 0))
        r["repeated"] += int(np.count_nonzero(dt == 0))
        r["repeated_same_value"] += int(np.count_nonzero((dt == 0) & (v[1:] == v[:-1])))
        r["values"] += v.size
        r["nan"] += int(np.count_nonzero(~np.isfinite(v)))
        r["negative"] += int(np.count_nonzero(v < 0))
        r["zero"] += int(np.count_nonzero(v == 0))
        r["max"] = max(r["max"], float(np.nanmax(v)))
        sizes.append(len(ts))
        t, k = np.unique(ts, return_index=True)  # the first value at each time
        series[key] = (t, v[k].astype(float))
    # The channels of a node do not all have the same timestamps: the node's
    # record is their union.
    u = np.unique(np.concatenate([t for t, _ in series.values()]))
    du = np.diff(u)
    # The interval seen by one channel (x_1x), repeated timestamps left out.
    d1 = np.diff(series[("x", "1x")][0])
    a = attrs(f, n)
    cap = a["exposure_gap_cap_seconds"]
    hist = Counter(np.where(d1 < 55, "<55 s", np.where(d1 <= 3660, "55 s to 61 min", ">61 min")).tolist())
    r.update(min_channel_samples=min(sizes), max_channel_samples=max(sizes), times=len(u),
             first_s=int(u[0]), last_s=int(u[-1]), span_s=int(u[-1] - u[0]),
             step_s_p05_p25_p50_p75_p95=[float(x) for x in np.percentile(d1, [5, 25, 50, 75, 95])],
             median_step_s=float(np.median(d1)), step_share={k: c / len(d1) for k, c in hist.items()},
             longest_gap_days=float(du.max() / 86400), cap_s=cap,
             covered_drop_gaps_s=float(du[du <= cap].sum()), covered_clip_gaps_s=float(np.minimum(du, cap).sum()),
             attr_covered_s=a["exposure_covered_seconds"], attr_span_s=a["exposure_span_seconds"])
    # Is "overall" the root sum of squares of the seven bands?
    ratio, unambig = [], []
    for ax in "xyz":
        common = series[(ax, "overall")][0]
        for b in BANDS:
            common = np.intersect1d(common, series[(ax, b)][0], assume_unique=True)
        at = lambda b: series[(ax, b)][1][np.searchsorted(series[(ax, b)][0], common)]
        rss = np.sqrt(sum(at(b) ** 2 for b in BANDS))
        ratio.append(at("overall")[rss > 0.005] / rss[rss > 0.005])
        # The same test where no timestamp repeats and every channel has the
        # same times, so that no pairing choice is involved.
        chans = [cr.read_array(ch[(ax, b)]["timestamps"]) for b in BANDS + ["overall"]]
        once = [t[np.isin(t, t[1:][t[1:] == t[:-1]], invert=True)] for t in chans]
        clean = once[0]
        for t in once[1:]:
            clean = np.intersect1d(clean, t, assume_unique=True)
        rss = np.sqrt(sum(series[(ax, b)][1][np.searchsorted(series[(ax, b)][0], clean)] ** 2 for b in BANDS))
        ov = series[(ax, "overall")][1][np.searchsorted(series[(ax, "overall")][0], clean)]
        unambig.append((ov / np.where(rss > 0, rss, np.nan))[rss > 0.005])
    c = np.concatenate(unambig)
    r["overall_unambiguous"] = {"n": int(c.size), "within_1pct": int((abs(c - 1) <= 0.01).sum()),
                                "within_5pct": int((abs(c - 1) <= 0.05).sum())}
    q = np.concatenate(ratio)
    r["overall_over_rss_p05_p50_p95"] = [float(x) for x in np.percentile(q, [5, 50, 95])] if q.size else None
    ori = {ax: {attrs(f, n, f"{ax}_{b}_rms")["ChannelOrientation"] for b in BANDS + ["overall"]} for ax in "xyz"}
    r["orientations"] = {ax: sorted(o) for ax, o in ori.items()}
    r["orientations_distinct"] = len(set().union(*ori.values())) == 3
    nodes.append(r)
    by_asset[f].append((u, cap, r))

assets = []
for f, ns in sorted(by_asset.items()):
    # Time covered by at least one node, each gap clipped at that node's cap.
    iv = sorted((s, e) for u, cap, _ in ns
                for s, e in zip(u[:-1].tolist(), np.minimum(u[1:], u[:-1] + int(cap)).tolist()))
    cov, end = 0, -1 << 60
    for s, e in iv:
        if e > end:
            cov += e - max(s, end)
            end = e
    assets.append({"file": f, "machine_type": attrs(f)["machine_type"], "nodes": len(ns),
                   "span_s": max(r["last_s"] for *_, r in ns) - min(r["first_s"] for *_, r in ns),
                   "covered_union_s": cov})


def dist(x):
    return dict(zip(["min", "p25", "median", "p75", "max"], map(float, np.percentile(x, [0, 25, 50, 75, 100]))))


yr = lambda k, rows: sum(r[k] for r in rows) / YEAR
names = sorted({k for ch in tree.values() for k in {b for _, b in ch}})
summary = {
    "files": len(by_asset), "nodes": len(nodes), "datasets": sum(2 * r["channels"] for r in nodes) + len(other),
    "datasets_outside_the_layout": len(other),
    "machine_types": Counter(a["machine_type"] for a in assets),
    "nodes_per_asset": Counter(str(a["nodes"]) for a in assets),
    "channel_names": names, "axes": sorted({a for ch in tree.values() for a, _ in ch}),
    "nodes_with_24_channels": sum(r["channels"] == 24 for r in nodes),
    "node_times_total": sum(r["times"] for r in nodes), "values_total": sum(r["values"] for r in nodes),
    "years_node_covered_attr": yr("attr_covered_s", nodes),
    "years_node_covered_clip_gaps": yr("covered_clip_gaps_s", nodes),
    "years_node_covered_drop_gaps": yr("covered_drop_gaps_s", nodes),
    "years_node_span": yr("span_s", nodes),
    "years_asset_covered_union": yr("covered_union_s", assets), "years_asset_span": yr("span_s", assets),
    "asset_span_years": dist([a["span_s"] / YEAR for a in assets]),
    "assets_span_over_1y": sum(a["span_s"] > YEAR for a in assets),
    "assets_span_over_2y": sum(a["span_s"] > 2 * YEAR for a in assets),
    "node_median_step_s": dist([r["median_step_s"] for r in nodes]),
    "node_median_step_s_counts": dict(sorted(Counter(r["median_step_s"] for r in nodes).items())),
    "nodes_median_step_under_55_s": sum(r["median_step_s"] < 55 for r in nodes),
    "nodes_median_step_over_61_min": sum(r["median_step_s"] > 3660 for r in nodes),
    "gap_cap_over_median_step": dist([r["cap_s"] / r["median_step_s"] for r in nodes]),
    "attr_span_errors": {r["file"] + "/" + r["node"]: r["span_s"] - r["attr_span_s"]
                         for r in nodes if r["span_s"] != r["attr_span_s"]},
    "attr_covered_errors_clip": {r["file"] + "/" + r["node"]: r["covered_clip_gaps_s"] - r["attr_covered_s"]
                                 for r in nodes if r["covered_clip_gaps_s"] != r["attr_covered_s"]},
    "longest_gap_days": max(r["longest_gap_days"] for r in nodes),
    "nodes_with_unequal_channel_lengths": sum(r["min_channel_samples"] != r["max_channel_samples"] for r in nodes),
    **{k: sum(r[k] for r in nodes) for k in
       ("nan", "negative", "zero", "length_mismatch", "backward_steps", "repeated", "repeated_same_value")},
    "nodes_with_repeats": sum(r["repeated"] > 0 for r in nodes),
    "nodes_over_10pct_repeats": {r["file"] + "/" + r["node"]: r["repeated"] / r["values"]
                                 for r in nodes if r["repeated"] > 0.1 * r["values"]},
    "nodes_without_three_distinct_orientations": [r["file"] + "/" + r["node"] for r in nodes if not r["orientations_distinct"]],
    "overall_over_rss_median_across_nodes": dist([r["overall_over_rss_p05_p50_p95"][1] for r in nodes if r.get("overall_over_rss_p05_p50_p95")]),
    "largest_values": sorted(((r["max"], r["file"] + "/" + r["node"]) for r in nodes), reverse=True)[:5],
}
tot = {k: sum(r["overall_unambiguous"][k] for r in nodes) for k in ("n", "within_1pct", "within_5pct")}
summary["pdf"] = {
    "observations_sum_of_longest_channel": sum(r["max_channel_samples"] for r in nodes),
    "observations_sum_of_shortest_channel": sum(r["min_channel_samples"] for r in nodes),
    "observations_mean_channel": sum(r["values"] / 24 for r in nodes),
    "observations_distinct_node_times": sum(r["times"] for r in nodes),
    "gap_cap_over_3_s_counts": dict(sorted(Counter(r["cap_s"] / 3 for r in nodes).items())),
    "nodes_gap_cap_is_3x_median_step": sum(abs(r["cap_s"] / 3 / r["median_step_s"] - 1) < 0.02 for r in nodes),
    "nodes_covered_equals_clip": sum(r["covered_clip_gaps_s"] == r["attr_covered_s"] for r in nodes),
    "nodes_covered_equals_drop": sum(r["covered_drop_gaps_s"] == r["attr_covered_s"] for r in nodes),
    "nodes_span_equal": sum(r["span_s"] == r["attr_span_s"] for r in nodes),
    "nodes_median_step_1min_to_1h": sum(59 <= r["median_step_s"] <= 3600 for r in nodes),
    "overall_vs_rss_unambiguous": tot,
    "nodes_90pct_of_overall_within_1pct": sum(
        r["overall_unambiguous"]["within_1pct"] >= 0.9 * r["overall_unambiguous"]["n"] for r in nodes),
    "figure2_asset_13389654_present": any("13389654" in a["file"] for a in assets),
}
json.dump({"summary": summary, "assets": assets, "nodes": nodes}, sys.stdout, indent=1)

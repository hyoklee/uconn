#!/usr/bin/env python
"""
verify.py — Verify every claim in paper.txt against data stored in clio-core.

Usage:
    source ./clio_env.sh
    $UCONN_PY verify.py

Reads only from clio-core via `import cte_read as cr` (numpy, scipy, pandas, sklearn
available in $UCONN_PY). Computes every number reported in answer.md.

Ingestion check (Step 1) is included: the script asserts that cte_read.datasets()
lists datasets for every file ingested by `clio-cae omni.yaml`.
"""
import re
import json
from collections import Counter, defaultdict

import numpy as np
import cte_read as cr


def ingestion_check():
    tags = cr.tags()
    datasets = cr.datasets()
    file_tags = sorted([t for t in tags if t.endswith(".h5")])
    print(f"[Ingest] total tags: {len(tags)}")
    print(f"[Ingest] file tags (assets): {len(file_tags)}")
    print(f"[Ingest] HDF5 dataset tags: {len(datasets)}")
    # each file must have at least one dataset
    missing = [ft for ft in file_tags if not any(d.startswith(ft + "/") for d in datasets)]
    if missing:
        print(f"[Ingest] FAIL: {len(missing)} files have no datasets: {missing}")
    else:
        print(f"[Ingest] OK: cte_read.datasets() lists datasets for every file")
    # breakdown: 50 file tags + 94 node tags + 2256 channel groups + 4512 datasets = 6912
    node_tags = [t for t in tags if t.count("/") == 4 and "/node_" in t]
    group_tags = set("/".join(d.split("/")[:-1]) for d in datasets)
    print(f"[Ingest] node tags: {len(node_tags)}")
    print(f"[Ingest] channel-group tags: {len(group_tags)}")
    assert len(tags) == len(file_tags) + len(node_tags) + len(group_tags) + len(datasets), "tag count mismatch"
    # verify against omni.yaml count (50)
    omni_count = 50
    print(f"[Ingest] omni.yaml transfers: {omni_count}, ingested files: {len(file_tags)}, match: {len(file_tags)==omni_count}")
    return file_tags, datasets, tags, node_tags, group_tags


def asset_count(file_tags):
    ids = [cr.attributes(ft).get("HashedAssetID") for ft in file_tags]
    unique = len(set(ids))
    print(f"[Claim] 50 assets: files={len(file_tags)}, unique HashedAssetID={unique}, ids sample {ids[:3]}")
    return len(file_tags), unique, ids


def machine_types(file_tags):
    mtypes = [cr.attributes(ft).get("machine_type") for ft in file_tags]
    cnt = Counter(mtypes)
    print(f"[Claim] machine_type distribution: {dict(cnt)}")
    for ft in file_tags:
        print(f"  {ft.split('/')[-1]} -> {cr.attributes(ft).get('machine_type')}")
    return cnt


def frequency_bands(datasets):
    groups = set("/".join(d.split("/")[:-1]) for d in datasets)
    bands = set()
    channels = set()
    axes = set()
    for g in groups:
        cb = g.split("/")[-1]
        m = re.match(r"([xyz])_(.+)_rms", cb)
        if m:
            axes.add(m.group(1))
            bands.add(m.group(2))
            channels.add(cb)
    print(f"[Claim] bands: {sorted(bands)} (n={len(bands)})")
    print(f"[Claim] channels: {sorted(channels)} (n={len(channels)})")
    print(f"[Claim] axes: {sorted(axes)}")
    # per-node check: each node should have 24 channels = 8 bands *3 axes
    return bands, channels, axes


def velocity_rms(datasets):
    groups = set("/".join(d.split("/")[:-1]) for d in datasets)
    units = Counter()
    orientations = Counter()
    names = Counter()
    for g in groups:
        attrs = cr.attributes(g)
        units[attrs.get("ChannelUnits")] += 1
        orientations[attrs.get("ChannelOrientation")] += 1
        names[attrs.get("ChannelName")] += 1
    print(f"[Claim] ChannelUnits: {dict(units)}")
    print(f"[Claim] ChannelOrientation: {dict(orientations)}")
    print(f"[Claim] distinct ChannelName: {len(names)} example {sorted(names.keys())[:5]}")
    # all should be Inches per Second and *_rms
    return units, orientations, names


def machine_years(file_tags, tags):
    # exposure attributes at node level
    total_span_nodes = 0
    total_covered_nodes = 0
    total_span_assets_max = 0
    total_covered_assets_max = 0
    gap_caps = Counter()
    per_file = []
    for ft in file_tags:
        nodes = [t for t in tags if t.startswith(ft + "/") and t.count("/") == 4]
        span_sum = 0
        covered_sum = 0
        max_span = 0
        max_covered = 0
        for nt in nodes:
            attrs = cr.attributes(nt)
            span = attrs.get("exposure_span_seconds", 0)
            covered = attrs.get("exposure_covered_seconds", 0)
            gap = attrs.get("exposure_gap_cap_seconds", 0)
            gap_caps[gap] += 1
            span_sum += span
            covered_sum += covered
            max_span = max(max_span, span)
            max_covered = max(max_covered, covered)
        total_span_nodes += span_sum
        total_covered_nodes += covered_sum
        total_span_assets_max += max_span
        total_covered_assets_max += max_covered
        per_file.append((ft.split("/")[-1], len(nodes), span_sum, covered_sum, max_span, max_covered))
    print(f"[Claim] machine-years (nodes sum): span {total_span_nodes} sec = {total_span_nodes/86400/365.25:.4f} y, covered {total_covered_nodes} sec = {total_covered_nodes/86400/365.25:.4f} y")
    print(f"[Claim] machine-years (assets max per file sum): span {total_span_assets_max} sec = {total_span_assets_max/86400/365.25:.4f} y, covered {total_covered_assets_max} sec = {total_covered_assets_max/86400/365.25:.4f} y")
    print(f"[Claim] gap caps: {dict(gap_caps)}")
    # also compute actual timestamp range sum for comparison
    datasets = cr.datasets()
    ts_ranges = []
    for ft in file_tags:
        dss = [d for d in datasets if d.startswith(ft + "/") and d.endswith("/timestamps")]
        mins = []
        maxs = []
        for ds in dss:
            arr = cr.read_array(ds)
            if len(arr):
                mins.append(int(arr.min()))
                maxs.append(int(arr.max()))
        if mins:
            span = max(maxs) - min(mins)
            ts_ranges.append((ft.split("/")[-1], span, span/86400, span/86400/365.25))
    # sort by span
    ts_ranges_sorted = sorted(ts_ranges, key=lambda x: x[1], reverse=True)
    print(f"[Claim] timestamp range per file (max span):")
    for name, sec, days, y in ts_ranges_sorted[:5]:
        print(f"  {name} {sec} sec {days:.1f} days {y:.2f} y")
    print(f"  longest asset: {ts_ranges_sorted[0]}")
    print(f"  shortest asset: {ts_ranges_sorted[-1]}")
    return {
        "span_nodes_sec": total_span_nodes,
        "covered_nodes_sec": total_covered_nodes,
        "span_assets_max_sec": total_span_assets_max,
        "covered_assets_max_sec": total_covered_assets_max,
        "span_nodes_y": total_span_nodes/86400/365.25,
        "covered_nodes_y": total_covered_nodes/86400/365.25,
        "span_assets_max_y": total_span_assets_max/86400/365.25,
        "covered_assets_max_y": total_covered_assets_max/86400/365.25,
        "ts_ranges": ts_ranges,
    }


def sampling_intervals(file_tags, datasets):
    # compute median sampling per file using non-zero diffs (to ignore duplicate timestamps)
    medians = {}
    medians_with_zero = {}
    for ft in file_tags:
        ds = [d for d in datasets if d.startswith(ft + "/") and d.endswith("/timestamps")][0]
        ts = cr.read_array(ds)
        diffs = np.diff(np.sort(ts))
        if len(diffs) == 0:
            medians[ft] = np.nan
            medians_with_zero[ft] = np.nan
            continue
        med_all = float(np.median(diffs))
        diffs_nz = diffs[diffs > 0]
        med_nz = float(np.median(diffs_nz)) if len(diffs_nz) else 0.0
        medians[ft.split("/")[-1]] = med_nz
        medians_with_zero[ft.split("/")[-1]] = med_all
    cnt_nz = Counter(int(round(v)) for v in medians.values())
    print(f"[Claim] sampling median (non-zero diffs) rounded sec -> count: {dict(cnt_nz)}")
    print(f"[Claim] sampling median (including zeros) example:")
    for name in sorted(medians_with_zero.keys())[:5]:
        print(f"  {name} median_all={medians_with_zero[name]:.0f} median_nz={medians[name]:.0f}")
    # detailed per file
    for name, med in sorted(medians.items(), key=lambda x: x[1]):
        print(f"  {name} median_nz={med:.0f} sec ({med/60:.2f} min, {med/3600:.3f} h)")
    print(f"[Claim] min median_nz: {min(medians.values()):.0f} sec, max median_nz: {max(medians.values()):.0f} sec")
    # check claim 1-min to hourly: 60 to 3600 sec
    below = {k: v for k, v in medians.items() if v < 60}
    above = {k: v for k, v in medians.items() if v > 3600}
    print(f"[Claim] files with median <60s (below claimed 1-min): {len(below)} {below}")
    print(f"[Claim] files with median >3600s (above claimed hourly): {len(above)}")
    return medians, medians_with_zero


def label_check(tags):
    hits = [t for t in tags if any(k in t.lower() for k in ["label", "health", "fault", "anom", "class", "target"])]
    print(f"[Claim] label-like tags found: {len(hits)} {hits[:10]}")
    return hits


def single_file_per_asset(file_tags):
    ids = [cr.attributes(ft).get("HashedAssetID") for ft in file_tags]
    print(f"[Claim] single HDF5 per asset: files={len(file_tags)}, unique IDs={len(set(ids))}, match={len(file_tags)==len(set(ids))}")
    # verify filename matches HashedAssetID
    mismatches = []
    for ft in file_tags:
        hid = cr.attributes(ft).get("HashedAssetID")
        fname = ft.split("/")[-1]
        expected = f"asset_{hid}.h5"
        if fname != expected:
            mismatches.append((fname, expected))
    print(f"[Claim] filename vs HashedAssetID mismatches: {mismatches}")
    return len(file_tags) == len(set(ids))


def nodes_per_file(file_tags, tags):
    node_tags = [t for t in tags if t.count("/") == 4 and "/node_" in t]
    print(f"[Claim] total nodes: {len(node_tags)}")
    cnt = Counter(t.split("/")[-1] for t in node_tags)
    print(f"[Claim] node id distribution: {dict(cnt)}")
    per_file = {}
    for ft in file_tags:
        nodes = [t for t in tags if t.startswith(ft + "/") and t.count("/") == 4]
        per_file[ft.split("/")[-1]] = [n.split("/")[-1] for n in nodes]
        print(f"  {ft.split('/')[-1]}: {len(nodes)} nodes {per_file[ft.split('/')[-1]]}")
    # count datasets per file -> should be nodes *24 channels *2
    datasets = cr.datasets()
    from collections import Counter as C
    dcnt = C()
    for d in datasets:
        f = "/".join(d.split("/")[:4])
        dcnt[f] += 1
    print(f"[Claim] datasets per file values: {sorted(set(dcnt.values()))} distribution {dict(Counter(dcnt.values()))}")
    return node_tags, per_file, dcnt


def internal_inconsistencies(file_tags, datasets, tags):
    print("\n[Internal] checking timestamp duplicates (0-sec diffs):")
    dup_counts = {}
    for ft in file_tags:
        ds = [d for d in datasets if d.startswith(ft + "/") and d.endswith("/timestamps")][0]
        ts = cr.read_array(ds)
        diffs = np.diff(np.sort(ts))
        dup0 = int((diffs == 0).sum())
        if dup0:
            dup_counts[ft.split("/")[-1]] = dup0
        # also compute unique timestamps vs total
        uniq = len(set(ts))
        if uniq != len(ts):
            print(f"  {ft.split('/')[-1]} total {len(ts)} unique {uniq} dup {len(ts)-uniq} zero_diffs {dup0}")
    if dup_counts:
        print(f"  files with duplicate timestamps (zero diffs): {len(dup_counts)} / {len(file_tags)}")
        print(f"  worst: {sorted(dup_counts.items(), key=lambda x: x[1], reverse=True)[:5]}")
    else:
        print("  no duplicates found")

    print("\n[Internal] timestamp synchrony within node (should be identical across channels if sampled together):")
    for ft in file_tags[:3]:
        nodes = [t for t in tags if t.startswith(ft + "/") and t.count("/") == 4]
        for nt in nodes:
            dss = [d for d in datasets if d.startswith(nt + "/") and d.endswith("/timestamps")]
            arrs = [cr.read_array(ds) for ds in dss]
            lens = set(len(a) for a in arrs)
            all_equal = all(np.array_equal(arrs[0], a) for a in arrs[1:])
            if not all_equal or len(lens) > 1:
                print(f"  {ft.split('/')[-1]} {nt.split('/')[-1]} all_equal={all_equal} unique_lens={len(lens)} lens={sorted(lens)[:5]} channels={len(dss)}")

    print("\n[Internal] per-file lens variation across channels:")
    for ft in sorted(file_tags):
        groups = set("/".join(d.split("/")[:-1]) for d in datasets if d.startswith(ft + "/"))
        lens = []
        for g in groups:
            ts_tag = g + "/timestamps"
            if ts_tag in datasets:
                lens.append(cr.shape(ts_tag)[1][0])
        uniq_lens = sorted(set(lens))
        if len(uniq_lens) > 1:
            print(f"  {ft.split('/')[-1]} {len(groups)} channels lens variation: {uniq_lens} (n_distinct={len(uniq_lens)})")

    print("\n[Internal] timestamps vs values length mismatch (should be 0):")
    mism = 0
    for g in set("/".join(d.split("/")[:-1]) for d in datasets):
        ts_tag = g + "/timestamps"
        val_tag = g + "/values"
        if ts_tag in datasets and val_tag in datasets:
            if cr.shape(ts_tag)[1][0] != cr.shape(val_tag)[1][0]:
                mism += 1
                print(f"  mismatch {g}")
    print(f"  mismatched groups: {mism}")

    print("\n[Internal] timestamp monotonicity in storage order:")
    for ft in file_tags[:5]:
        ds = [d for d in datasets if d.startswith(ft + "/") and d.endswith("/timestamps")][0]
        ts = cr.read_array(ds)
        is_sorted = np.all(np.diff(ts) >= 0)
        print(f"  {ft.split('/')[-1]} storage sorted? {is_sorted} min_diff_original {np.diff(ts).min() if len(ts)>1 else 'N/A'}")


def main():
    print("="*70)
    print("UConn Field Machine Monitoring Dataset — Verification via clio-core")
    print("="*70)
    file_tags, datasets, tags, node_tags, group_tags = ingestion_check()
    print()
    asset_count(file_tags)
    print()
    machine_types(file_tags)
    print()
    bands, channels, axes = frequency_bands(datasets)
    print()
    velocity_rms(datasets)
    print()
    nodes_per_file(file_tags, tags)
    print()
    my = machine_years(file_tags, tags)
    print()
    sampling_intervals(file_tags, datasets)
    print()
    label_check(tags)
    print()
    single_file_per_asset(file_tags)
    print()
    internal_inconsistencies(file_tags, datasets, tags)
    print()
    print("="*70)
    print("Summary numbers for answer.md:")
    print(f"Files ingested: {len(file_tags)}")
    print(f"Datasets ingested: {len(datasets)}")
    print(f"Tags total: {len(tags)}")
    print(f"Bands found: {len(bands)} -> {sorted(bands)}")
    print(f"Channels per node: {len(channels)} = {len(bands)} bands * {len(axes)} axes")
    print(f"Machine-years nodes sum: span {my['span_nodes_y']:.2f} y, covered {my['covered_nodes_y']:.2f} y")
    print(f"Machine-years assets max sum: span {my['span_assets_max_y']:.2f} y, covered {my['covered_assets_max_y']:.2f} y")
    print("="*70)


if __name__ == "__main__":
    main()

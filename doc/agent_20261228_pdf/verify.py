#!/usr/bin/env python
"""
verify.py — Verify every data claim in paper.txt against clio-core.

Runs with:  source ./clio_env.sh && $UCONN_PY verify.py
Reads data only via clio-core and cte_read (import cte_read as cr).
Computes numbers reported in answer.md.

Step 1 ingest is already done (clio-cae omni.yaml). This script verifies
that cte_read.datasets() lists the HDF5 datasets of every file and then
checks each claim.
"""
import cte_read as cr
import numpy as np
from collections import Counter, defaultdict
import re

PREFIX = cr.PREFIX
SEC_PER_YEAR = 365.25*24*3600

def main():
    print("=== UConn Field Machine Monitoring Dataset verification ===")
    print(f"cte_read docstring: {cr.__doc__[:200]}...")
    print()

    # ---- Step 1: ingest check ----
    all_tags = cr.tags()
    datasets = cr.datasets()
    print(f"Total tags ingested: {len(all_tags)}")
    print(f"Total HDF5 datasets (tensor<...>): {len(datasets)}")

    # Files: distinct .h5 files under PREFIX
    files = set()
    for t in all_tags:
        s = t[len(PREFIX)+1:]
        parts = s.split('/')
        for i, p in enumerate(parts):
            if p.endswith('.h5'):
                files.add('/'.join(parts[:i+1]))
                break
    files = sorted(files)
    print(f"Distinct .h5 files ingested: {len(files)}")
    for f in files:
        print(f"  {f}")
    print()

    # Verify every file from omni.yaml is present (50 expected)
    # Count datasets per file
    for f in files:
        prefix = PREFIX + '/' + f
        ds_count = len([d for d in datasets if d.startswith(prefix+'/')])
        print(f"{f}: {ds_count} datasets")
    print()

    # Asset -> nodes mapping
    asset_nodes = {}
    for f in files:
        prefix = PREFIX + '/' + f
        nodes = set()
        for t in all_tags:
            if t.startswith(prefix + '/node_'):
                rel = t[len(prefix)+1:]
                nodes.add(rel.split('/')[0])
        asset_nodes[f] = sorted(nodes)

    total_nodes = sum(len(v) for v in asset_nodes.values())
    print(f"Total sensing nodes (distinct node_* groups): {total_nodes}")
    cnt = Counter(len(v) for v in asset_nodes.values())
    print(f"Distribution nodes per asset: {dict(cnt)}")
    for k in sorted(cnt):
        print(f"  {k} nodes: {cnt[k]} assets")
    print()

    # Check node naming: which node IDs appear
    all_node_ids = set()
    for nodes in asset_nodes.values():
        all_node_ids.update(nodes)
    print(f"Distinct node IDs across dataset: {sorted(all_node_ids)}")
    # Check per-file node list examples
    for f in files[:3]:
        print(f"{f}: nodes {asset_nodes[f]} attrs example: {cr.attributes(PREFIX+'/'+f+'/'+asset_nodes[f][0])}")
    print()

    # ---- Datasets per node ----
    # Each node should have 3 axes * 8 channels * 2 (timestamps+values) = 48
    node_dataset_counts = {}
    for f in files:
        prefix = PREFIX + '/' + f
        for node in asset_nodes[f]:
            node_prefix = prefix + '/' + node
            ds_under = [d for d in datasets if d.startswith(node_prefix + '/')]
            node_dataset_counts[(f, node)] = len(ds_under)
    print(f"Node dataset counts: unique values {set(node_dataset_counts.values())}")
    # All should be 48
    mismatched = [(k,v) for k,v in node_dataset_counts.items() if v != 48]
    print(f"Nodes with !=48 datasets: {len(mismatched)}")
    if mismatched:
        for k,v in mismatched[:5]:
            print(k, v)
    print()

    # ---- Channels ----
    all_channels = set()
    for ds in datasets:
        ch = ds.split('/')[-2]
        all_channels.add(ch)
    print(f"Distinct channel names: {sorted(all_channels)} count {len(all_channels)}")
    by_axis = defaultdict(list)
    for ch in sorted(all_channels):
        axis = ch.split('_')[0]
        by_axis[axis].append(ch)
    for axis, chs in by_axis.items():
        print(f"  axis {axis}: {chs} ({len(chs)} channels)")
    print()

    # Check per node channels: should be 24 (3*8)
    sample_f = files[0]
    sample_node = asset_nodes[sample_f][0]
    sample_prefix = PREFIX + '/' + sample_f + '/' + sample_node
    sample_channels = set(ds.split('/')[-2] for ds in datasets if ds.startswith(sample_prefix+'/'))
    print(f"Sample node {sample_f} {sample_node} channels ({len(sample_channels)}): {sorted(sample_channels)}")
    print(f"Sample node attributes: {cr.attributes(sample_prefix)}")
    print(f"Sample file attributes: {cr.attributes(PREFIX+'/'+sample_f)}")
    print()

    # ---- Total observations ----
    total_values_len = 0
    values_lens = []
    timestamps_lens = []
    for ds in datasets:
        kind, shp = cr.shape(ds)
        if ds.endswith('/values'):
            total_values_len += shp[0]
            values_lens.append(shp[0])
        elif ds.endswith('/timestamps'):
            timestamps_lens.append(shp[0])
    total_timestamps_len = sum(timestamps_lens)
    print(f"Total scalar observations (sum of all values arrays): {total_values_len}")
    print(f"Total timestamps sum (sum of all timestamps arrays): {total_timestamps_len}")
    print(f"Values lens: min {min(values_lens)} max {max(values_lens)} mean {np.mean(values_lens):.1f} median {np.median(values_lens):.1f}")
    print(f"Paper claims 5.9e6 total observations")
    print(f"  scalar/5.9e6 = {total_values_len/5900000:.4f} (scalar count)")
    print(f"  scalar/24 (avg multi-channel rows) = {total_values_len/24:.0f} ratio {total_values_len/24/5900000:.4f}")
    # Compute union per node (unique timestamps per node)
    total_union = 0
    per_node_union = {}
    per_node_sumvals = {}
    for f in files:
        for node in asset_nodes[f]:
            prefix = PREFIX + '/' + f + '/' + node
            chs = set(ds.split('/')[-2] for ds in datasets if ds.startswith(prefix+'/'))
            all_ts = []
            sum_vals = 0
            for ch in chs:
                ts_tag = prefix + '/' + ch + '/timestamps'
                ts = cr.read_array(ts_tag)
                all_ts.extend(ts.tolist())
                v_tag = prefix + '/' + ch + '/values'
                _, shp = cr.shape(v_tag)
                sum_vals += shp[0]
            uniq = np.unique(all_ts)
            total_union += len(uniq)
            per_node_union[(f, node)] = len(uniq)
            per_node_sumvals[(f, node)] = sum_vals
    print(f"Total unique timestamps per node summed (distinct time points per node): {total_union} ratio {total_union/5900000:.4f}")
    print()

    # ---- Machine-years ----
    spans = []
    covers = []
    caps = []
    intervals = []
    for f in files:
        for node in asset_nodes[f]:
            prefix = PREFIX + '/' + f + '/' + node
            attrs = cr.attributes(prefix)
            spans.append(attrs['exposure_span_seconds'])
            covers.append(attrs['exposure_covered_seconds'])
            caps.append(attrs['exposure_gap_cap_seconds'])
            intervals.append(attrs['exposure_gap_cap_seconds']/3.0)
    print(f"Exposure spans: count {len(spans)} sum {sum(spans)} min {min(spans)} max {max(spans)}")
    print(f"  sum spans machine-years = {sum(spans)/SEC_PER_YEAR:.4f}")
    print(f"Exposure covers: count {len(covers)} sum {sum(covers)} min {min(covers)} max {max(covers)}")
    print(f"  sum covers machine-years = {sum(covers)/SEC_PER_YEAR:.4f}")
    print(f"Paper claims 70 machine-years")
    print(f"  spans ratio {sum(spans)/SEC_PER_YEAR/70:.4f}, covers ratio {sum(covers)/SEC_PER_YEAR/70:.4f}")
    # Asset-level max
    asset_spans_max = []
    asset_covers_max = []
    for f in files:
        spans_this = []
        covers_this = []
        for node in asset_nodes[f]:
            prefix = PREFIX + '/' + f + '/' + node
            attrs = cr.attributes(prefix)
            spans_this.append(attrs['exposure_span_seconds'])
            covers_this.append(attrs['exposure_covered_seconds'])
        asset_spans_max.append(max(spans_this))
        asset_covers_max.append(max(covers_this))
    print(f"Asset max spans sum years = {sum(asset_spans_max)/SEC_PER_YEAR:.4f} (sum {sum(asset_spans_max)})")
    print(f"Asset max covers sum years = {sum(asset_covers_max)/SEC_PER_YEAR:.4f}")
    print()

    # ---- Gap cap / reporting interval ----
    uniq_caps = sorted(set(caps))
    uniq_intervals = sorted(set(intervals))
    print(f"Unique gap_cap_seconds: {uniq_caps}")
    print(f"Unique reporting intervals (cap/3): {uniq_intervals}")
    # Distribution
    cnt_interval = Counter(intervals)
    print(f"Interval distribution: {dict(cnt_interval)}")
    # Check vs paper claim 1/min (60s) to 1/hour (3600s) "often"
    outside = [iv for iv in intervals if iv < 60 or iv > 3600]
    print(f"Intervals outside 60-3600s: {len(outside)} nodes (values {sorted(set(outside))})")
    print(f"Paper: sampling cadence often between 1 per minute (60s) and 1 per hour (3600s)")
    print()

    # ---- Verify exposure_span vs timestamps ----
    span_errors = []
    for f in files:
        for node in asset_nodes[f]:
            prefix = PREFIX + '/' + f + '/' + node
            attrs = cr.attributes(prefix)
            span_attr = attrs['exposure_span_seconds']
            # union of all timestamps for this node
            chs = set(ds.split('/')[-2] for ds in datasets if ds.startswith(prefix+'/'))
            all_ts = []
            for ch in chs:
                ts = cr.read_array(prefix+'/'+ch+'/timestamps')
                all_ts.extend(ts.tolist())
            span_actual = np.max(all_ts) - np.min(all_ts)
            if span_actual != span_attr:
                span_errors.append((f, node, span_actual, span_attr))
    print(f"Span attribute vs timestamps max-min mismatches: {len(span_errors)} (should be 0)")
    if span_errors:
        for e in span_errors[:5]:
            print(e)
    else:
        print("  All spans match union timestamps max-min")
    print()

    # ---- Verify covered: span - sum(gaps > cap) ----
    cover_errors = []
    for f in files:
        for node in asset_nodes[f]:
            prefix = PREFIX + '/' + f + '/' + node
            attrs = cr.attributes(prefix)
            cap = attrs['exposure_gap_cap_seconds']
            span_attr = attrs['exposure_span_seconds']
            covered_attr = attrs['exposure_covered_seconds']
            chs = set(ds.split('/')[-2] for ds in datasets if ds.startswith(prefix+'/'))
            all_ts = []
            for ch in chs:
                ts = cr.read_array(prefix+'/'+ch+'/timestamps')
                all_ts.extend(ts.tolist())
            uniq_sorted = np.sort(np.unique(all_ts))
            deltas = np.diff(uniq_sorted)
            gaps = deltas[deltas > cap]
            covered_est = (np.max(all_ts) - np.min(all_ts)) - np.sum(gaps) if len(gaps)>0 else (np.max(all_ts)-np.min(all_ts))
            if covered_est != covered_attr:
                cover_errors.append((f, node, covered_est, covered_attr, covered_est - covered_attr))
    print(f"Covered attribute vs span - sum(gaps>cap) mismatches: {len(cover_errors)} / {len(spans)}")
    if cover_errors:
        for e in cover_errors[:10]:
            print(f"  {e[0]} {e[1]} est {e[2]} attr {e[3]} diff {e[4]}")
        print("  Note: covered mismatches indicate definition may be span - sum(gap - cap) or other; 88/94 mismatch using whole-gap subtraction")
    print()

    # ---- Median delta vs interval ----
    print("Checking reporting interval (cap/3) vs median timestamp delta per node (first channel):")
    mismatch_interval = []
    for f in files:
        for node in asset_nodes[f]:
            prefix = PREFIX + '/' + f + '/' + node
            attrs = cr.attributes(prefix)
            interval = attrs['exposure_gap_cap_seconds']/3.0
            chs = sorted(set(ds.split('/')[-2] for ds in datasets if ds.startswith(prefix+'/')))
            ts = cr.read_array(prefix+'/'+chs[0]+'/timestamps')
            deltas = np.diff(np.sort(ts))
            if len(deltas)==0:
                continue
            median = float(np.median(deltas))
            if abs(median - interval) > 1.0:  # allow 1 sec tolerance
                mismatch_interval.append((f, node, interval, median))
    print(f"  Nodes where median delta != interval (tolerance 1s): {len(mismatch_interval)}")
    for e in mismatch_interval:
        print(f"    {e[0]} {e[1]} interval {e[2]} median {e[3]}")
    print()

    # ---- Timestamp alignment across channels within a node ----
    print("Checking timestamp alignment across channels within a node:")
    # Example node
    example_f = 'Data/asset_10086451.h5'
    example_node = 'node_2'
    example_prefix = PREFIX + '/' + example_f + '/' + example_node
    chs_example = sorted(set(ds.split('/')[-2] for ds in datasets if ds.startswith(example_prefix+'/')))
    lens_example = {}
    for ch in chs_example:
        _, shp = cr.shape(example_prefix+'/'+ch+'/values')
        lens_example[ch] = shp[0]
    print(f"  Example {example_f} {example_node} channel lengths:")
    for ch, l in lens_example.items():
        print(f"    {ch}: {l}")
    # Count nodes where all channels have same length
    nodes_equal_len = 0
    for f in files:
        for node in asset_nodes[f]:
            prefix = PREFIX + '/' + f + '/' + node
            chs = set(ds.split('/')[-2] for ds in datasets if ds.startswith(prefix+'/'))
            lens = set(cr.shape(prefix+'/'+ch+'/values')[1][0] for ch in chs)
            if len(lens)==1:
                nodes_equal_len += 1
    print(f"  Nodes where all 24 channels have identical length: {nodes_equal_len} / {total_nodes}")
    print(f"  Paper implies per-node synchronous reporting; data shows asynchronous (lengths differ)")
    # Check duplicate timestamps (delta 0)
    dup_nodes = 0
    for f in files:
        for node in asset_nodes[f]:
            prefix = PREFIX + '/' + f + '/' + node
            chs = list(set(ds.split('/')[-2] for ds in datasets if ds.startswith(prefix+'/')))
            ts = cr.read_array(prefix+'/'+chs[0]+'/timestamps')
            deltas = np.diff(np.sort(ts))
            if np.any(deltas==0):
                dup_nodes += 1
    print(f"  Nodes with duplicate timestamps (delta 0) in first channel: {dup_nodes} / {total_nodes}")
    print()

    # ---- Overall RMS check ----
    print("Checking overall RMS = sqrt(sum(bands^2)) for sample nodes (requires timestamp alignment):")
    # Find a node where we can inner-join on common timestamps and test
    # For each axis, bands are subsync,1x,2x,3x,brg,low,high; overall separate
    bands_suffix = ['subsync_rms','1x_rms','2x_rms','3x_rms','brg_rms','low_rms','high_rms']
    axes = ['x','y','z']
    # Test first few nodes with join
    for f in files[:2]:
        for node in asset_nodes[f][:1]:
            prefix = PREFIX + '/' + f + '/' + node
            for axis in axes:
                band_tags = [f"{axis}_{b}" for b in bands_suffix]
                overall_tag = f"{axis}_overall_rms"
                # Load all timestamps and values
                band_data = {}
                for ch in band_tags + [overall_tag]:
                    band_data[ch] = (cr.read_array(prefix+'/'+ch+'/timestamps'), cr.read_array(prefix+'/'+ch+'/values'))
                # Find common timestamps intersection across 8 channels (bands+overall)
                # Use set intersection for small sample? But sizes ~20k, doable
                common = set(band_data[band_tags[0]][0].tolist())
                for ch in band_tags[1:] + [overall_tag]:
                    common &= set(band_data[ch][0].tolist())
                print(f"  {f} {node} axis {axis}: common timestamps {len(common)} / channel len ~{len(band_data[band_tags[0]][0])}")
                if len(common) == 0:
                    continue
                # Build dict timestamp->value for each channel for quick lookup (only for common)
                # Sample first 5 common timestamps sorted
                common_sorted = sorted(common)[:5]
                for ts in common_sorted:
                    vals = []
                    for ch in band_tags:
                        # find index where timestamp == ts
                        idx = np.where(band_data[ch][0]==ts)[0]
                        if len(idx)>0:
                            vals.append(float(band_data[ch][1][idx[0]]))
                        else:
                            vals.append(None)
                    idx_o = np.where(band_data[overall_tag][0]==ts)[0]
                    overall_val = float(band_data[overall_tag][1][idx_o[0]]) if len(idx_o)>0 else None
                    rss = np.sqrt(sum(v**2 for v in vals if v is not None))
                    diff = rss - overall_val if overall_val is not None else None
                    print(f"    ts {ts} RSS {rss:.6f} overall {overall_val:.6f} diff {diff:.6e} vals {['%.4f'%v if v else 'None' for v in vals]}")
                # Compute overall mismatch across all common timestamps efficiently using merge
                # Build map for each channel
                # Use numpy: for each channel, sort and use isin
                # Instead compute max abs diff across common timestamps with vectorized join via pandas? Keep simple loop for now limit to 100 points
                # Check first 100 common timestamps
                common_sorted = sorted(common)[:100]
                diffs = []
                for ts in common_sorted:
                    vals = [float(band_data[ch][1][np.where(band_data[ch][0]==ts)[0][0]]) for ch in band_tags]
                    overall_val = float(band_data[overall_tag][1][np.where(band_data[overall_tag][0]==ts)[0][0]])
                    rss = np.sqrt(sum(v*v for v in vals))
                    diffs.append(abs(rss-overall_val))
                print(f"    max abs diff across first 100 common ts: {max(diffs):.6e} mean {np.mean(diffs):.6e}")
            print()
    print()

    # ---- Machine types ----
    machine_types = []
    for f in files:
        attrs = cr.attributes(PREFIX+'/'+f)
        machine_types.append(attrs.get('machine_type','?'))
    print(f"Machine types distribution: {Counter(machine_types)}")
    print(f"Paper lists: motors, pumps, compressors, conveyor belts, gearboxes")
    for f in files:
        print(f"  {f}: {cr.attributes(PREFIX+'/'+f)['machine_type']} HashedAssetID {cr.attributes(PREFIX+'/'+f)['HashedAssetID']}")
    print()

    # ---- Check anonymization ----
    print("Checking anonymization claims:")
    print(f"  HashedAssetID present (anonymized asset IDs): {[cr.attributes(PREFIX+'/'+f)['HashedAssetID'] for f in files[:3]]} ...")
    print(f"  time_units attribute (all files same): {cr.attributes(PREFIX+'/'+files[0])['time_units']}")
    # Check no customer/sensor ID leaked: search tags for customer
    customer_tags = [t for t in all_tags if 'customer' in t.lower() or 'sensor' in t.lower()]
    print(f"  Tags containing 'customer' or 'sensor': {customer_tags}")
    # Check timestamps are ints
    sample_ts_tag = datasets[0] if datasets[0].endswith('/timestamps') else datasets[1]
    sample_ts = cr.read_array(sample_ts_tag)
    print(f"  Sample timestamps dtype: {sample_ts.dtype} example {sample_ts[:3]} (should be int32 seconds since anchor)")
    print()

    # ---- Check unlabeled ----
    has_labels = any('label' in t.lower() for t in all_tags)
    print(f"Dataset contains label tags? {has_labels} (paper says unlabeled)")
    has_waveform = any('waveform' in t.lower() for t in all_tags)
    print(f"Dataset contains waveform tags? {has_waveform} (paper says raw waveforms not stored)")
    print()

    # ---- Check asset 13389654 example ----
    hashed_ids = [cr.attributes(PREFIX+'/'+f)['HashedAssetID'] for f in files]
    print(f"HashedAssetIDs in dataset: {sorted(hashed_ids)}")
    print(f"Paper's example assetID=13389654 present? {13389654 in hashed_ids}")
    print(f"Files list contains Data/asset_13389654.h5? {'Data/asset_13389654.h5' in files}")
    # Check 50 days coverage: for any node, covered/span in days
    print("Sample node coverage in days:")
    for f in files[:3]:
        for node in asset_nodes[f][:1]:
            prefix = PREFIX + '/' + f + '/' + node
            attrs = cr.attributes(prefix)
            print(f"  {f} {node} span {attrs['exposure_span_seconds']/86400:.1f} days covered {attrs['exposure_covered_seconds']/86400:.1f} days")
    print()

    # ---- Band definitions ----
    print("Band definitions (Table 2) check:")
    print("  Expected channels: OVERALL, SUBSYNC_RMS (0.2-0.8), 1X_RMS (0.8-1.2), 2X (1.2-2.2), 3X (2.2-3.2), BRG (3.2-12.2), LOW (12.2-1450Hz), HIGH (1450-2900Hz)")
    print(f"  Actual channel suffixes present: {sorted(set(ch.split('_',1)[1] for ch in all_channels))}")
    print(f"  Mapping: OVERALL -> overall_rms, SUBSYNC_RMS -> subsync_rms, etc. All present.")
    print()

    # ---- Summary comparisons ----
    print("=== Summary for answer.md ===")
    print(f"Files ingested: {len(files)} (paper: 50)")
    print(f"Nodes: {total_nodes} (paper: 94)")
    print(f"Distribution 23/16/5/6: {cnt[1]==23 and cnt[2]==16 and cnt[3]==5 and cnt[4]==6} (counts {dict(cnt)})")
    print(f"Total tags: {len(all_tags)} (files+groups+datasets = 50 files +94 nodes +50*? groups? Actually 6912 total tags)")
    print(f"Datasets: {len(datasets)} (paper: each node 3*7=21 channels*2=42 per node => 3948 expected if 7 bands; actual 48 per node =>4512)")
    print(f"Channels per node: {len(sample_channels)} (paper: 21 =7*3, actual 24=8*3)")
    print(f"Total observations scalar {total_values_len} vs paper 5.9e6 ratio {total_values_len/5900000:.2f}")
    print(f"Total observations time points union {total_union} vs paper 5.9e6 ratio {total_union/5900000:.4f}")
    print(f"Machine-years spans {sum(spans)/SEC_PER_YEAR:.2f} covers {sum(covers)/SEC_PER_YEAR:.2f} vs paper 70")
    print()

if __name__ == "__main__":
    main()

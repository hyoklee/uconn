#!/usr/bin/env python3
"""Check that clio-core holds every HDF5 dataset of <dir>, value for value.

usage: PYTHONPATH=bench/uconn:$PYTHONPATH compare_cte.py <dir>
(after `source bench/uconn/clio_env.sh` and the ingest). Compares dtype,
shape and bytes, and the attributes of files and groups, against h5py. Prints one JSON document; exit 1 on any
mismatch or missing dataset.
"""
import json
import os
import sys

import cte_read as cr
import h5py
import numpy as np

root = sys.argv[1]
have = set(cr.datasets())
ok, bad, nbytes, attr_ok = 0, [], 0, 0


def check(tag, ds):
    global ok, nbytes
    if tag not in have:
        bad.append([tag, "missing"])
        return
    try:
        a, b = ds[()], cr.read_array(tag)
        if h5py.check_string_dtype(ds.dtype) and ds.dtype.kind == "O":
            a = np.array([x.decode() for x in np.ravel(a)], dtype=object).reshape(ds.shape)
            same = a.shape == b.shape and bool(np.all(a == b))
        else:
            a = np.asarray(a)
            same = a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes()
    except Exception as e:  # report it and go on with the other datasets
        bad.append([tag, repr(e)])
        return
    if same:
        ok += 1
        nbytes += ds.size * ds.dtype.itemsize
    else:
        bad.append([tag, f"differs: {ds.dtype}{ds.shape} vs {b.dtype}{b.shape}"])


def check_attrs(tag, obj):
    """Files and groups: the attributes, if there are any."""
    global attr_ok
    want = {k: v.tolist() if hasattr(v, "tolist") else v for k, v in obj.attrs.items()}
    if want and cr.attributes(tag) != want:
        bad.append([tag, f"attributes differ: {want} vs {cr.attributes(tag)}"])
    else:
        attr_ok += bool(want)


for d, _, fs in os.walk(root):
    for name in sorted(fs):
        p = os.path.join(d, name)
        if not h5py.is_hdf5(p):
            continue
        base = f"{cr.PREFIX}/{os.path.relpath(p, root)}"
        with h5py.File(p, "r") as f:
            check_attrs(base, f)
            f.visititems(lambda n, o: (check if isinstance(o, h5py.Dataset) else check_attrs)(f"{base}/{n}", o))
print(json.dumps({"identical": ok, "bytes": nbytes, "attribute_sets_identical": attr_ok, "problems": bad}, indent=1))
sys.exit(1 if bad or not ok else 0)

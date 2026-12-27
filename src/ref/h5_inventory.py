#!/usr/bin/env python3
"""Inventory of every HDF5 file under a directory, as JSON.

usage: h5_inventory.py <dir>
Per file: size, root and group attributes, and each dataset's dtype, shape,
chunks, filter and attributes. No values are read. Files run in parallel.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import h5py


def plain(v):
    if hasattr(v, "tolist"):
        v = v.tolist()
    if isinstance(v, (list, tuple)):
        return [plain(x) for x in v]
    if isinstance(v, bytes):
        return v.decode("utf-8", "replace")
    return v if isinstance(v, (int, float, str, bool)) else str(v)


def attrs(obj):
    return {k: plain(v) for k, v in obj.attrs.items()}


def one(path):
    out = {"bytes": os.path.getsize(path), "groups": {}, "datasets": {}}
    with h5py.File(path, "r") as f:
        out["attrs"] = attrs(f)

        def visit(name, obj):
            if isinstance(obj, h5py.Dataset):
                out["datasets"][name] = {
                    "dtype": str(obj.dtype), "shape": plain(obj.shape or ()),
                    "chunks": plain(obj.chunks or ()), "compression": obj.compression,
                    "attrs": attrs(obj)}
            else:
                out["groups"][name] = attrs(obj)

        f.visititems(visit)
    return out


if __name__ == "__main__":
    root = sys.argv[1]
    paths = sorted(os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs)
    paths = [p for p in paths if h5py.is_hdf5(p)]
    with ProcessPoolExecutor(min(16, max(1, len(paths)))) as ex:
        res = dict(zip((os.path.relpath(p, root) for p in paths), ex.map(one, paths)))
    print(json.dumps(res, indent=1))

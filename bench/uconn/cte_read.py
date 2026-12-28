"""Read the UConn Field Machine Monitoring Dataset out of clio-core (CTE).

`clio-cae omni/uconn_field_machines.omni.yaml` ingests every file of
Dataset.zip under the tag prefix "uconn/field_machines":
  uconn/field_machines/<file>          a non-HDF5 file: read_bytes(tag)
  uconn/field_machines/<file>/<path>   an HDF5 dataset: read_array(tag),
                                       shape(tag), attributes(tag)
Files and HDF5 groups are tags too, and hold their HDF5 attributes:
attributes("uconn/field_machines/<file>[/<group>]").
datasets() lists the HDF5 dataset tags; tags(regex) lists any tags.
Environment: `source clio_env.sh` first. Adapted from ~/sub bench/sub.
"""
import json
import os
import re

import numpy as np

import clio_cte_core_ext as cte

PREFIX = os.environ.get("UCONN_PREFIX", "uconn/field_machines")
_client = None


def connect():
    """Attach to the running clio-core runtime (once per process). Building a
    cte.Tag before this crashes the process."""
    global _client
    if _client is None:
        if not cte.clio_init(cte.RuntimeMode.kClient, False):
            raise RuntimeError("clio_init failed: is the runtime up?")
        if not cte.initialize_cte(os.environ["CLIO_SERVER_CONF"], cte.PoolQuery.Local()):
            raise RuntimeError("initialize_cte failed")
        _client = cte.get_cte_client()
    return _client


def tags(regex=None):
    """Tag names matching a full-string regex (default: everything ingested)."""
    return sorted(connect().TagQuery(regex or re.escape(PREFIX) + "/.*", 0, cte.PoolQuery.Local()))


def blobs(tag_name):
    connect()
    return list(cte.Tag(tag_name).GetContainedBlobs())


def _blob(tag, name):
    return tag.GetBlob(name, tag.GetBlobSize(name))


def _chunks(tag):
    names = [b for b in tag.GetContainedBlobs() if b.startswith("chunk_")]
    names.sort(key=lambda b: int(b[6:]))
    return b"".join(bytes(_blob(tag, b)) for b in names)


def datasets(regex=None):
    """Tags of the ingested HDF5 datasets. Files stored as bytes also have a
    description ("binary<...>"), so only "tensor<...>" ones count."""
    return [t for t in tags(regex) if "description" in blobs(t) and _description(t).startswith("tensor<")]


def _description(tag_name):
    connect()
    text = _blob(cte.Tag(tag_name), "description")
    return (text if isinstance(text, str) else bytes(text).decode()).strip()


def shape(tag_name):
    """(dtype, shape), from a description such as "tensor<float32, 101, 7>"."""
    text = _description(tag_name)
    m = re.fullmatch(r"tensor<(\w+)((?:, *\d+)*)>", text)
    if not m:
        raise ValueError(f"{tag_name}: description {text!r}")
    return m.group(1), tuple(int(x) for x in re.findall(r"\d+", m.group(2)))


def attributes(tag_name):
    """HDF5 attributes stored with a tag, as a dict ({} if none)."""
    connect()
    t = cte.Tag(tag_name)
    if "attributes" not in t.GetContainedBlobs():
        return {}
    raw = _blob(t, "attributes")
    return json.loads(raw if isinstance(raw, str) else bytes(raw).decode() or "{}")


def read_array(tag_name):
    """An ingested HDF5 dataset as a numpy array."""
    kind, shp = shape(tag_name)
    raw = _chunks(cte.Tag(tag_name))
    if kind == "vstring":  # variable-length strings, each NUL-terminated
        return np.array([x.decode() for x in raw.split(b"\0")[:-1]], dtype=object).reshape(shp)
    return np.frombuffer(raw, dtype=np.dtype(kind)).reshape(shp)


def read_bytes(tag_name):
    """A file ingested as binary, as bytes."""
    connect()
    return _chunks(cte.Tag(tag_name))

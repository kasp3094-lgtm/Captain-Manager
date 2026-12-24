"""Fewer triangles for the same shape (meshoptimizer), for people seen from afar."""
from __future__ import annotations

import ctypes

import meshoptimizer as mo
import numpy as np

# The Python package calls this one function without saying how wide its numbers are.
_simplify = mo.simplifier.lib.meshopt_simplifyWithAttributes
_u, _f, _n = ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_float), ctypes.c_size_t
_simplify.argtypes = [_u, _u, _n, _f, _n, _n, _f, _n, _f, _n, ctypes.POINTER(ctypes.c_ubyte), _n, ctypes.c_float, ctypes.c_uint, _f]
_simplify.restype = _n


def simplify(p, n, t, target):
    """At most about `target` triangles of `t`, keeping places `p` and normals `n` as they are."""
    if len(t) <= target:
        return t
    idx = t.reshape(-1).astype(np.uint32)
    out = np.zeros_like(idx)
    pos = np.ascontiguousarray(p, np.float32)
    att = np.ascontiguousarray(n, np.float32)
    k = mo.simplify_with_attributes(out, idx, pos, att, np.array([0.35, 0.35, 0.35], np.float32), target_index_count=int(target) * 3, target_error=0.05)
    return out[:k].reshape(-1, 3).astype(int)

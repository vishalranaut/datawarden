"""Distribution drift detectors: PSI, Jensen-Shannon divergence, and KS statistic."""
from __future__ import annotations

import math


def _histogram(values: list[float], edges: list[float]) -> list[float]:
    counts = [0] * (len(edges) - 1)
    for v in values:
        placed = False
        for i in range(len(counts)):
            if (edges[i] <= v < edges[i + 1]) or (i == len(counts) - 1 and v == edges[-1]):
                counts[i] += 1
                placed = True
                break
        if not placed:
            if v < edges[0]:
                counts[0] += 1
            else:
                counts[-1] += 1
    total = max(1, len(values))
    return [max(1e-6, c / total) for c in counts]


def _make_edges(ref: list[float], bins: int = 10) -> list[float]:
    lo = min(ref)
    hi = max(ref)
    if lo == hi:
        return [lo - 0.5, hi + 0.5]
    step = (hi - lo) / bins
    return [lo + i * step for i in range(bins)] + [hi]


def psi(reference: list[float], current: list[float], *, bins: int = 10) -> float:
    """Population Stability Index (PSI)."""
    edges = _make_edges(reference, bins=bins)
    p = _histogram(reference, edges)
    q = _histogram(current, edges)
    return sum((qi - pi) * math.log(qi / pi) for pi, qi in zip(p, q))


def js_divergence(reference: list[float], current: list[float], *, bins: int = 10) -> float:
    """Symmetric Jensen-Shannon divergence (base-2, bounded in [0, 1])."""
    edges = _make_edges(reference + current, bins=bins)
    p = _histogram(reference, edges)
    q = _histogram(current, edges)
    sp = sum(p)
    sq = sum(q)
    p = [x / sp for x in p]
    q = [x / sq for x in q]
    m = [0.5 * (pi + qi) for pi, qi in zip(p, q)]
    kl_pm = sum(pi * math.log2(pi / mi) for pi, mi in zip(p, m) if pi > 0)
    kl_qm = sum(qi * math.log2(qi / mi) for qi, mi in zip(q, m) if qi > 0)
    return 0.5 * (kl_pm + kl_qm)


def ks_statistic(reference: list[float], current: list[float]) -> float:
    """Two-sample Kolmogorov-Smirnov supremum distance D in [0, 1]."""
    if not reference or not current:
        raise ValueError("Samples must be non-empty")
    if any(math.isnan(v) for sample in (reference, current) for v in sample):
        raise ValueError("Samples must not contain NaN")
    a = sorted(reference)
    b = sorted(current)
    n, m = len(a), len(b)
    i = j = 0
    max_d = 0.0
    while i < n and j < m:
        # Evaluate both empirical CDFs at the same point, including all ties.
        v = min(a[i], b[j])
        while i < n and a[i] == v:
            i += 1
        while j < m and b[j] == v:
            j += 1
        max_d = max(max_d, abs(i / n - j / m))
    return max_d

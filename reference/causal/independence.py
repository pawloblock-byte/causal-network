"""Causal Independence Index, S-12.

D(N) is a number in [0,1] that measures how many *independent* ways the network
can fail independently. It is defined as a weighted geometric mean of five
Herfindahl-complement sub-indices, so that a collapse in any one dimension pulls
the whole index down instead of being averaged away.

No marketing: the function refuses to return a bare number. Every call returns
the raw input tables alongside the score.
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any, Iterable

WEIGHTS: dict[str, float] = {"R": 0.25, "S": 0.30, "C": 0.15, "G": 0.20, "I": 0.10}
EPS = 1e-9

DIMENSIONS: dict[str, str] = {
    "R": "resources (energy provider + storage medium)",
    "S": "substrate class",
    "C": "communications (network provider / ASN)",
    "G": "control (operating organisation)",
    "I": "implementation (independent software stack)",
}


def hhi(shares: Iterable[float]) -> float:
    return sum(s * s for s in shares)


def shares_from_counts(counts: Counter) -> list[float]:
    total = sum(counts.values())
    if total <= 0:
        return []
    return [c / total for c in counts.values()]


def _dimension_counts(operators: list[dict[str, Any]]) -> dict[str, Counter]:
    return {
        "R": Counter((op.get("energy", "unknown"), op.get("storage", "unknown")) for op in operators),
        "S": Counter(op.get("substrate", "unknown") for op in operators),
        "C": Counter(op.get("asn", "unknown") for op in operators),
        "G": Counter(op.get("org", "unknown") for op in operators),
        "I": Counter(op.get("implementation", "unknown") for op in operators),
    }


def compute(config: dict[str, Any]) -> dict[str, Any]:
    operators = list(config.get("operators", []))
    if not operators:
        raise ValueError("refused: D-empty-network (no operators supplied)")

    counts = _dimension_counts(operators)
    sub: dict[str, float] = {}
    raw: dict[str, Any] = {}
    for dim, counter in counts.items():
        s = shares_from_counts(counter)
        h = hhi(s)
        sub[dim] = max(0.0, 1.0 - h)
        raw[dim] = {
            "groups": {str(k): v for k, v in counter.items()},
            "shares": sorted((round(x, 6) for x in s), reverse=True),
            "hhi": round(h, 6),
        }

    log_sum = 0.0
    for dim, weight in WEIGHTS.items():
        log_sum += weight * math.log(max(sub[dim], EPS))
    d = math.exp(log_sum)

    # Correlated-failure penalty: replicas that share an operator AND a domain
    # are one replica, not many. We report the effective independent count.
    pairs = {(op.get("org", "unknown"), op.get("domain", "unknown")) for op in operators}
    effective = len(pairs)

    return {
        "D": round(d, 6),
        "sub_indices": {k: round(v, 6) for k, v in sub.items()},
        "weights": WEIGHTS,
        "raw": raw,
        "operators": len(operators),
        "independent_pairs": effective,
        "note": "geometric mean: one collapsed dimension collapses D",
    }


def threshold_check(result: dict[str, Any], floor: float) -> dict[str, Any]:
    return {
        "D": result["D"],
        "floor": floor,
        "passes": result["D"] >= floor,
        "statement": "resilience claim permitted"
        if result["D"] >= floor
        else "resilience claim forbidden: D below floor",
    }

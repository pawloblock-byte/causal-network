"""Causal Network v1.0 reference implementation.

Deterministic kernel, invariant checker, proof gate, substrate transition
simulator, independence index, and survival benchmarks. Not for production.
"""

from .constants import GENESIS_ID, MAX_SUPPLY_ATOMS, PROTOCOL_ID, PROTOCOL_VERSION

__all__ = ["PROTOCOL_ID", "PROTOCOL_VERSION", "GENESIS_ID", "MAX_SUPPLY_ATOMS"]
__version__ = PROTOCOL_VERSION

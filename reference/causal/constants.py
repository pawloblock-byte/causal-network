"""Canonical constants, S-00. Nothing here may be overridden at runtime."""

from __future__ import annotations

from .canonical import hash_value

PROTOCOL_NAME = "causal-network"
PROTOCOL_VERSION = "1.0.0"

# --- units -----------------------------------------------------------------
ATOM = 1
CU = 100_000_000                      # atoms per Causal Unit
MAX_SUPPLY_CU = 10_000_000
MAX_SUPPLY_ATOMS = MAX_SUPPLY_CU * CU  # 10^15

# --- issuance schedule (frozen) -------------------------------------------
# (release epoch in years, amount released at that epoch in CU)
ISSUANCE_SCHEDULE: tuple[tuple[int, int], ...] = (
    (0, 1_000_000),
    (4, 2_000_000),
    (8, 2_000_000),
    (16, 1_500_000),
    (32, 1_500_000),
    (64, 1_000_000),
    (128, 1_000_000),
)

CUMULATIVE_CAPS_CU: tuple[int, ...] = tuple(
    sum(amount for _, amount in ISSUANCE_SCHEDULE[: i + 1]) for i in range(len(ISSUANCE_SCHEDULE))
)

GENESIS_ALLOCATION_CU: dict[str, int] = {
    "infrastructure": 300_000,
    "liquidity": 250_000,
    "continuity": 250_000,
    "contributors": 200_000,
}

# --- fees ------------------------------------------------------------------
BASE_FEE_MIN = 1
BASE_FEE_MAX = 1_000
BASE_FEE_DENOM = 8
BURN_ALLOWED = 0
FEE_DESTINATION = "causal:protocol-fees"

# --- consensus -------------------------------------------------------------
QUORUM_NUM = 2
QUORUM_DEN = 3            # quorum is strictly greater than 2/3
VALIDATOR_WEIGHT = 1      # constitutional constant, never a function of balance
MIN_VALIDATORS = 4
MAX_DRIFT = 120           # seconds
TS_WINDOW = 900           # seconds

# --- time ------------------------------------------------------------------
SECONDS_PER_YEAR = 31_556_952  # 365.2425 days

# --- substrate / independence ---------------------------------------------
MIN_DOMAINS = 3
MIN_IMPLEMENTATIONS = 2
MIN_OPERATORS = 4
D_FLOOR = 0.60

LAYERS: tuple[str, ...] = (
    "L1-substrate-interface",
    "L2-abstract-causal-model",
    "L3-causal-identity",
    "L4-causal-consensus",
    "L5-proof-and-verification",
    "L6-security",
    "L7-replication-and-recovery",
    "L8-universal-application",
    "L9-economic",
)

INVARIANT_IDS: tuple[str, ...] = tuple(f"I{i}" for i in range(1, 10))

INVARIANT_TITLES: dict[str, str] = {
    "I1": "Identity independence",
    "I2": "Substrate independence",
    "I3": "Rule non-monopoly",
    "I4": "Ownership freedom",
    "I5": "Fixed supply",
    "I6": "Proof-gated change",
    "I7": "No single point of failure",
    "I8": "Transparency and independent verification",
    "I9": "Historical compatibility",
}


def _constant_block() -> dict:
    """The immutable numeric core that defines protocol identity."""
    return {
        "name": PROTOCOL_NAME,
        "version": PROTOCOL_VERSION,
        "cu": CU,
        "max_supply_cu": MAX_SUPPLY_CU,
        "schedule": [list(x) for x in ISSUANCE_SCHEDULE],
        "caps_cu": list(CUMULATIVE_CAPS_CU),
        "genesis_allocation_cu": GENESIS_ALLOCATION_CU,
        "quorum": [QUORUM_NUM, QUORUM_DEN],
        "validator_weight": VALIDATOR_WEIGHT,
        "min_validators": MIN_VALIDATORS,
        "max_drift": MAX_DRIFT,
        "base_fee": [BASE_FEE_MIN, BASE_FEE_MAX, BASE_FEE_DENOM],
        "burn_allowed": BURN_ALLOWED,
        "layers": list(LAYERS),
        "invariants": list(INVARIANT_IDS),
    }


PROTOCOL_ID = hash_value("protocol:", _constant_block())


def genesis_digest() -> str:
    return hash_value(
        "genesis:",
        {
            "protocol_id": PROTOCOL_ID,
            "allocation": GENESIS_ALLOCATION_CU,
            "schedule": [list(x) for x in ISSUANCE_SCHEDULE],
        },
    )


GENESIS_ID = genesis_digest()

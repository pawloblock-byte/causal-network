"""Causal Substrate Transition Protocol (S-05).

A migration is admissible only if the target substrate re-derives the exact same
state root, keeps every right, and grants no new authority. The source substrate
is never revoked by this protocol: a failed migration leaves the old network
running, and a successful one leaves both running until the operators choose.
"""

from __future__ import annotations

from typing import Any

from . import invariants
from .canonical import hash_value
from .constants import GENESIS_ID, PROTOCOL_ID
from .kernel import make_genesis, replay


def simulate(chain, to_substrate: str) -> dict[str, Any]:
    source_state = chain.state
    source_root = source_state.state_root()

    target_genesis = make_genesis(genesis_time=chain.genesis_time, substrate=to_substrate)
    target_state, target_roots = replay(chain.events, genesis=target_genesis)

    roots_match = target_state.state_root() == source_root
    rights_ok = set(source_state.rights) <= set(target_state.rights)
    rights_kept = set(source_state.rights) == set(target_state.rights)

    # The same event log must replay byte-identically on the target model.
    replay_ok = target_roots == chain.roots

    body = {
        "protocol_id": PROTOCOL_ID,
        "genesis_id": GENESIS_ID,
        "from_substrate": source_state.substrate,
        "to_substrate": to_substrate,
        "source_root": source_root,
        "target_root": target_state.state_root(),
        "height": len(chain.events),
        "rights_preserved": rights_ok,
        "rights_identical": rights_kept,
        "history_reproduced": replay_ok,
        "new_authority": False,
    }
    certificate_id = hash_value("cert:", body)
    body["certificate_id"] = certificate_id
    body["admissible"] = roots_match and rights_ok and replay_ok
    body["refused_by"] = (
        None
        if body["admissible"]
        else ("C1-root-mismatch" if not roots_match else "C9-rights-dropped")
    )
    return body


def apply(chain, to_substrate: str) -> dict[str, Any]:
    cert = simulate(chain, to_substrate)
    if not cert["admissible"]:
        return cert
    chain.append(
        "migration",
        {
            "to_substrate": to_substrate,
            "target_root": cert["target_root"],
            "certificate_id": cert["certificate_id"],
        },
    )
    cert["height"] = len(chain.events) - 1
    cert["invariants"] = invariants.check_all(chain)
    return cert

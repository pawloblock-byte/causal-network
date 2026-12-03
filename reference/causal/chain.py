"""Chain container: append-only event log plus deterministic derived state."""

from __future__ import annotations

from typing import Any

from . import kernel
from .canonical import hash_value
from .kernel import Event, KernelError, State, make_genesis, replay
from .constants import PROTOCOL_ID


class Chain:
    def __init__(
        self,
        events: list[Event],
        genesis_time: int = 0,
        substrate: str = "reference-python",
        stored_roots: list[str] | None = None,
        funding: list[tuple[str, int]] | None = None,
    ) -> None:
        self.events = list(events)
        self.genesis_time = genesis_time
        self.substrate = substrate
        self.funding = list(funding or [])
        self._state: State | None = None
        self._roots: list[str] = []
        self.stored_roots = list(stored_roots) if stored_roots is not None else None

    # -- construction ------------------------------------------------------
    @staticmethod
    def genesis(
        genesis_time: int = 0,
        substrate: str = "reference-python",
        funding: list[tuple[str, int]] | None = None,
    ) -> "Chain":
        return Chain([], genesis_time=genesis_time, substrate=substrate, funding=funding)

    def _base_state(self) -> State:
        state = make_genesis(genesis_time=self.genesis_time, substrate=self.substrate)
        for address, atoms in self.funding:
            bucket = "causal:genesis:contributors"
            if state.accounts.get(bucket, 0) < atoms:
                raise KernelError("E-genesis-funding", "contributors bucket exhausted")
            state.accounts[bucket] -= atoms
            state.accounts[address] = state.accounts.get(address, 0) + atoms
        return state

    # -- derived -----------------------------------------------------------
    def _replay(self) -> None:
        state, roots = replay(self.events, genesis=self._base_state())
        self._state = state
        self._roots = roots

    @property
    def state(self) -> State:
        if self._state is None:
            self._replay()
        assert self._state is not None
        return self._state

    @property
    def roots(self) -> list[str]:
        if self._state is None:
            self._replay()
        return list(self._roots)

    @property
    def genesis_rights(self) -> tuple[str, ...]:
        return self._base_state().rights

    # -- mutation ----------------------------------------------------------
    def append(self, kind: str, payload: dict[str, Any]) -> Event:
        state = self.state
        parents = self.heads()
        logical = 1 + max((ev.logical_time for ev in self.events), default=0)
        ev = Event(
            height=len(self.events),
            kind=kind,
            payload=payload,
            parents=parents,
            logical_time=logical,
        )
        new_state = kernel.apply(state, ev)
        self.events.append(ev)
        if not self._roots:
            self._replay()          # materialise the root history once
        self._state = new_state
        if len(self._roots) == len(self.events):   # roots[0] is genesis
            self._roots.append(new_state.state_root())
        else:
            self._roots = self.roots + [new_state.state_root()]
        self.stored_roots = None
        return ev

    def heads(self) -> tuple[str, ...]:
        if not self.events:
            return ("genesis",)
        children = {p for ev in self.events for p in ev.parents}
        heads = [ev.digest for ev in self.events if ev.digest not in children]
        return tuple(sorted(heads))

    # -- integrity ---------------------------------------------------------
    def events_are_linked(self) -> bool:
        known = {"genesis"}
        for ev in self.events:
            if ev.height != len(known) - 1:
                return False
            if not ev.parents:
                return False
            if not set(ev.parents) <= known:
                return False
            if ev.digest in known:
                return False
            known.add(ev.digest)
        return True

    def roots_reproduce(self) -> bool:
        computed = self.roots
        if self.stored_roots is None:
            return True
        if len(computed) != len(self.stored_roots):
            return False
        return computed == self.stored_roots

    # -- serialisation -----------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        state = self.state
        return {
            "protocol": "causal-network",
            "version": "1.0.0",
            "protocol_id": PROTOCOL_ID,
            "genesis_id": hash_value("genesis-anchor:", {"genesis_time": self.genesis_time}),
            "genesis_time": self.genesis_time,
            "funding": [list(x) for x in self.funding],
            "substrate": state.substrate,
            "roots": self.roots,
            "events": [ev.to_dict() for ev in self.events],
            "state": state.to_dict(),
        }

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Chain":
        if d.get("protocol") != "causal-network":
            raise KernelError("file-not-causal-network")
        if d.get("protocol_id") != PROTOCOL_ID:
            raise KernelError("I1-identity-mismatch", "protocol_id differs from this specification")
        events = [Event.from_dict(e) for e in d.get("events", [])]
        chain = Chain(
            events,
            genesis_time=int(d.get("genesis_time", 0)),
            substrate=str(d.get("substrate", "reference-python")),
            stored_roots=list(d.get("roots", [])),
            funding=[(str(a), int(b)) for a, b in d.get("funding", [])],
        )
        return chain

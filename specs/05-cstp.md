# S-05 — Causal Substrate Transition Protocol (CSTP) (Normative)

Status: Normative. Implements CONSTITUTION C-1, C-2, C-9. Reference code:
`reference/causal/cstp.py`.

---

## 1. Purpose

CSTP moves the execution of the network from one substrate model to another while
preserving identity, state, and rights. "Substrate" is not a marketing word for hardware:
it is any medium that can represent `S` and execute `T` — silicon, optical, biological,
quantum, or a future medium nobody has built.

## 2. Admissibility

A single-substrate transition `a → b` is admissible iff:

```
protocol_id(a) = protocol_id(b)
state_root(a)  = state_root(b)
rights(a)      ⊆ rights(b)
history replays byte-identically under b's model
no new authority appears in b
```

If any clause fails, the transition is refused and the source substrate keeps running.
There is no destructive cut-over: a failed migration must leave the old network intact.

## 3. Stages

1. **Declare** the target's capabilities: state representation, transition execution,
   determinism, persistence, and time attestation.
2. **Prove representation**: the target can encode every reachable state losslessly.
3. **Prove execution**: the target's `apply` matches the reference on a conformance corpus.
4. **Replay**: run the full event log on the target and compare every root.
5. **Check rights**: the rights set must not shrink; a shrink is a constitutional act.
6. **Check authority**: no new privileged operation may exist in the target.
7. **Issue certificate**: only if all of the above hold.
8. **Coexist**: both substrates run in parallel until operators decide; the old one is
   never invalidated by protocol action.

## 4. Certificate

```json
{
  "certificate_id": "sha256",
  "protocol_id": "sha256",
  "genesis_id": "sha256",
  "from_substrate": "reference-python",
  "to_substrate": "optical-demo",
  "source_root": "sha256",
  "target_root": "sha256",
  "height": 42,
  "rights_preserved": true,
  "rights_identical": true,
  "history_reproduced": true,
  "new_authority": false,
  "admissible": true,
  "refused_by": null
}
```

`refused_by` is one of `C1-root-mismatch`, `C9-rights-dropped`, or `null`. Anything else is
a defect in the implementation, not a new rule.

## 5. What is not claimed

- v1.0 models a substrate as a pure function. It does not drive optical hardware, and it
  does not claim that biology or quantum hardware can run the protocol today.
- Migration proves that the *model* preserves semantics; it cannot prove that the physical
  device does not corrupt bits. That is the job of checksums and replication (S-07, S-12).
- Crossing to a substrate with no reliable clock freezes issuance (S-08 §5). A migration
  that would silently keep minting without time attestation is inadmissible.

## 6. Failure modes

| Failure | Detection | Response |
| --- | --- | --- |
| Target reorders dictionary iteration | root mismatch at some height | refuse; keep source live |
| Target normalises Unicode differently | canonical bytes differ | refuse; fix canonicalisation |
| Target cannot attest time | no quorum of timestamps | migrate state, halt issuance |
| Target adds a privileged op | authority check fails | refuse |
| Target silently truncates integers | root mismatch on large balances | refuse |

Each of these is testable, and the reference implementation tests the root-preservation
clause directly (`T5` in S-11).

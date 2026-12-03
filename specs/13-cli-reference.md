# S-13 — Command-Line Interface Contract (Normative)

Status: **Normative** for the v1.0 reference implementation. A conforming implementation MUST
provide every command in §1 with the same semantics, the same exit codes, and a JSON mode where
shown. It MAY add commands, and it MUST NOT silently change the meaning of an existing one.

The reference binary is `python3 -m causal` after `pip install -e reference/`.

---

## 1. Command surface

```
causal digest                       Print protocol_id and genesis_id.
causal init          --out FILE [--fund ADDR=CU]   Create a genesis chain file.
causal keygen        --out FILE      Create a demonstration keypair + address.
causal transfer      --chain FILE --from KEY --to ADDR --amount CU [--gas N]
causal epoch         --chain FILE --attested-unix TS --attestations K --validators M
causal state         --chain FILE [--json]
causal verify        --chain FILE [--json]
causal change        --package FILE [--json]
causal migrate       --chain FILE --to NAME [--out CERT]
causal independence  --config FILE [--json]
causal bench         --out DIR [--json]
```

Global flag `--json` switches human-readable output to a stable machine-readable object. Global flag
`--quiet` suppresses progress messages, never errors.

## 2. Exit codes

| Code | Meaning |
| --- | --- |
| 0 | Success; all checked invariants hold |
| 1 | The artefact is invalid (bad hash, replayed transition, invariant violation) |
| 2 | Usage error (missing flag, malformed JSON, unknown command) |
| 3 | Refused by a protocol rule (change rejected by the proof gate, epoch not admissible) |
| 4 | Capability absent in this implementation (must never be used for a silent fallback) |

A command that exits 3 or 4 MUST print the rule id that refused it, for example
`refused: G2-compatibility-missing`. Never exit 0 after a refusal.

## 3. Command semantics

### 3.1 `digest`

Prints:

```
protocol_id  sha256:...
genesis_id   sha256:...
```

Both values are derived from S-00 §7 over the files in the repository. Any edit to a normative file
changes `protocol_id`; that is intentional, so that a fork cannot masquerade as the same protocol.

### 3.2 `init --out FILE`

Creates `FILE` containing the genesis state: the frozen seven-entry issuance schedule, the four
genesis buckets of S-00 §2.2, `released = 1 000 000 CU`, `locked = 9 000 000 CU`, an empty event
log (genesis is implicit, it is not an event), and the protocol identifiers.

`init` is deterministic: the same arguments always produce a byte-identical genesis state — no
timestamps, no randomness. `--fund ADDR=CU` (repeatable) is an explicitly experimental convenience
for local chains: it debits the `contributors` bucket and credits `ADDR` inside the genesis state,
so that a user can exercise transfers without any privileged post-genesis command. The total funded
amount may not exceed the contributors bucket (200 000 CU). A production chain MUST be created
without `--fund`; the funded form exists to make the tutorial runnable, and it changes the genesis
bytes, not the rules.

### 3.3 `keygen --out FILE`

Writes a demonstration keypair. The reference implementation ships a **clearly labelled insecure**
HMAC-based demonstrator so that the repository runs with the standard library only. Production
deployments MUST bind a post-quantum adapter (ML-DSA-65 or later, see S-06). Any artefact produced
by the demonstrator carries `"alg": "hmac-sha256-demo"` and `verify` reports it as
`demo-cryptography` in its warnings, never as production-grade.

### 3.4 `transfer --chain FILE --from KEY --to ADDR --amount CU [--gas N]`

Appends one transfer event: debits `amount + fee`, credits `amount`, routes `fee` to the resource
providers pro rata to `gas`. Refuses (exit 1) if the balance is insufficient or if the resulting
state would break any invariant. Fee is never destroyed: `sum(balances) + escrow` is constant.

### 3.5 `epoch --chain FILE --attested-unix TS --attestations K --validators M`

Attempts to advance the release epoch. Admissible only if `K > 2M/3` (quorum), the attested
timestamp is within `MAX_DRIFT` of the median of the supplied attestations, and the schedule's next
cap is reached. If time attestations are insufficient, the command exits 3 with
`refused: S08-time-uncertain` and **no** issuance occurs. Issuance is all-or-nothing per epoch.

### 3.6 `state --chain FILE`

Human-readable: height, released, locked, account table, escrow, current epoch, next release time.

### 3.7 `verify --chain FILE`

Replays every event from genesis through the kernel, recomputes `state_root`, and evaluates the nine
invariants. Output object:

```json
{
  "valid": true,
  "protocol_id": "sha256:...",
  "genesis_id": "sha256:...",
  "height": 42,
  "state_root": "sha256:...",
  "released_atoms": 100000000000000,
  "locked_atoms": 900000000000000,
  "invariants": [{"id": "I5", "ok": true, "detail": "released+locked == MAX_SUPPLY"}],
  "warnings": [],
  "errors": []
}
```

`valid` is true only if every invariant is `ok` and there are no errors. Warnings (for example
`demo-cryptography`) do not make a chain invalid, but they do block a mainnet claim.

### 3.8 `change --package FILE`

Evaluates a change package against the proof gate (S-04). A package declares: `change_id`,
`target_layer`, `assumptions`, `claims` (which of I1–I9 it preserves and how), `proof` (artefact
digest plus verifier result), `compatibility` (certificate over the historical state roots), and
`kind` (`implementation | core-rule`). Output:

```json
{"accepted": false, "change_id": "sha256:...", "refused_by": "G2-compatibility-missing",
 "reasons": ["no certificate replaying historical state roots"]}
```

Acceptance is mechanical. There is no vote, no quorum of holders, and no operator discretion.

### 3.9 `migrate --chain FILE --to NAME [--out CERT]`

Simulates Causal Substrate Transition (S-05) from the current substrate to `NAME`: re-derives the
state under the target substrate model, compares `state_root`, re-checks all nine invariants, and
issues a Causal Continuity Certificate if and only if the roots match and no new authority appears
in the target. Exit 3 on mismatch. The source substrate is never invalidated by this command.

### 3.10 `independence --config FILE`

Computes the Causal Independence Index `D(N)` from a network description:

```json
{"operators": [
  {"id": "op-1", "domain": "eu-west", "energy": "grid-a", "software": "impl-a", "storage": "ssd"},
  {"id": "op-2", "domain": "us-east", "energy": "grid-b", "software": "impl-b", "storage": "hdd"}
]}
```

Output: `D` in `[0,1]`, the five sub-indices `R, S, C, G, I`, the weights used, and the raw
Herfindahl inputs, so that a reviewer can recompute the number by hand. Printing `D` without inputs
is a specification violation.

### 3.11 `bench --out DIR`

Runs the eight Causal Survival Benchmarks (S-11) against a generated network of configurable size
and writes one JSON report and one Markdown report per test, plus `index.json`. Reports contain the
attack model, assumptions, measured results, evidence artefacts, limits, discovered failure points,
and proposed fixes. `--json` prints the index object.

## 4. Non-goals of v1.0

The following are specified but deliberately **not** implemented in v1.0, and the CLI must not
pretend otherwise:

- Peer-to-peer transport, gossip, and devp2p-style networking.
- A production consensus network (v1.0 ships a deterministic simulator with quorum certificates).
- Persistent on-disk database and pruning.
- A production signature scheme (only the labelled demonstrator is present).
- RPC/HTTP APIs and a wallet GUI.
- Mainnet deployment of any kind.

`causal` therefore prints, on every run, a single line to stderr:
`reference build: not for production; see SECURITY.md`.

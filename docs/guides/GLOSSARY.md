# Glossary

One or two sentences each, alphabetical. Normative definitions
live in `specs/`; this page is the reading aid, not the source.

**Atom.** The smallest indivisible unit of value, `1` by
definition (S-00 §1). Balances are stored as integers of atoms;
100 000 000 atoms make one CU.

**Base fee.** The per-gas price of inclusion, bounded between 1
and 1000 atoms per gas and adjusted by a factor of 8 toward a 50 %
fullness target (S-00 §3). It prices work; it never destroys the
proceeds.

**Causal DAG.** The append-only, hash-linked graph of events in
which edges mean "happened before". It is the only history the
system recognises, and any state at any height is reproducible
from its genesis (C-9a).

**Causal Independence Index.** `D(N)` in `[0,1]`, the published
measure of how independently a network's replicas fail (S-12).
A resilience claim requires `D ≥ 0.60` published together with its
raw inputs.

**Causal Survival Benchmarks.** The eight tests that measure
whether the design survives its stated attack models (S-11). Run
them with `causal bench --out DIR`.

**Causal Unit (CU).** The displayed denomination, `10^8` atoms
(S-00 §1). It is a unit of account in a local chain file, not a
tradable instrument in v1.0.

**Chain file.** The file created by `causal init` and appended to by
`causal transfer`, holding the event log and current state. It is a
document you copy, not a database you maintain (S-13 §3.2). Its
byte format is implementation-defined; only its contents are fixed.

**Change package.** The structured artefact submitted to the
proof gate: `change_id`, `target_layer`, `assumptions`, `claims`,
`proof`, `compatibility`, `kind` (S-13 §3.8). Its acceptance is
computed, never voted on.

**change_id.** `sha256("change:" || canonical(change_package))`,
which pins a proposal to its exact text (S-00 §7).

**Compatibility certificate.** A certificate replaying historical
state roots to show a change reproduces the past. Missing it is
the classic refusal, `G2-compatibility-missing`.

**Continuity certificate.** The artefact issued by `causal
migrate` when a substrate transition preserves the state root and
introduces no new authority (C-1, S-05).

**CSTP.** The Causal Substrate Transition: moving execution to a
different substrate while preserving `state_root` and the rights
set (S-05). The source substrate is never invalidated by the
transition.

**Demo cryptography.** The `"alg": "hmac-sha256-demo"` key scheme
shipped so the reference build runs on the standard library
alone. It is explicitly insecure; production must bind a
post-quantum adapter such as ML-DSA-65 (S-06).

**Domain.** An independently failing environment — a legal
jurisdiction, a datacenter region, a power grid, an
administrative boundary. Distinct domains are an input to the
independence index, not a marketing adjective (S-00 §6).

**Epoch.** A release interval measured in years from genesis,
indexed 0 to 128 by the frozen seven-entry schedule (S-00 §2.1).
An epoch advances only when time is attested by a quorum.

**Escrow.** A holding account for value that cannot yet be routed,
including `escrow_fees`. Value in escrow stays inside `released`
and counts toward the supply identity, never as destruction
(S-00 §3).

**Event.** One signed, append-only transition in the causal DAG.
Applying events in order is the only way state comes into
existence.

**Finality.** The property that one quorum certificate exists for
a height. Two conflicting certificates at one height are a
provable fault, not a preference (S-00 §4).

**Gas.** An integer count of abstract computation steps, metering
what a transition costs (S-00 §1). One gas is one step; there is
no floating-point pricing.

**genesis_id.** `sha256(protocol_id || canonical(genesis_allocation)
|| canonical(issuance_schedule))`, pinning a chain to one genesis
(S-00 §7).

**Happens-before.** The partial order induced by the causal DAG.
Two events are concurrent when neither happens before the other,
which is exactly when a network cannot assert global finality.

**Herfindahl index.** The sum of squared shares used as the raw
input to each independence sub-index. Publishing `D` without these
inputs is a specification violation (S-13 §3.10).

**Independent operator.** A distinct legal and operational entity
running nodes. `MIN_OPERATORS` is 4; ten nodes under one operator
count as one (S-00 §6, C-7).

**Invariant.** One of the nine properties I1–I9 that every state
must satisfy. `causal verify` evaluates them all and reports one
result per invariant, not a single boolean.

**Kernel.** The pure function `apply(state, event)`, which does no
I/O, reads no clock, contacts no network and is deterministic
(C-2). Everything else in the system is a client of it.

**Proof gate.** The mechanical acceptance test
`Accept(P) = Verify(Q) ∧ Preserve(H) ∧ Compatible(C)` (C-6, S-04).
It replaces discretion with a verifier result and a rule id.

**protocol_id.** `sha256` over the canonical normative files
(S-00 §7). Editing any of them changes the identifier, which is
how a fork is prevented from posing as the same protocol.

**Quorum certificate.** The signed evidence, from more than 2/3 of
the validator set, that a height is final. Validators have equal
weight, so a certificate counts members, not balances.

**State root.** The Merkle root over sorted `(address, balance)`
pairs, domain-tagged `"state:"` (S-00 §7). Equal roots mean equal
balances, which is the whole basis of independent verification.

**Substrate.** Whatever physically executes the kernel — silicon,
optical, biological, quantum (C-2). The protocol constrains the
transition, not the medium.

**Time attestation.** A substrate's signed claim about the current
timestamp, usable only within `MAX_DRIFT` (120 s) of the median of
a quorum (S-00 §5). No quorum of attestations means no issuance.

**Validator weight.** The constant `1` assigned to every validator
(S-00 §4). It is a constitutional constant, not a parameter, and
no state field may make it depend on a balance.

**Warning.** A non-fatal finding in `verify` output, such as
`demo-cryptography`. Warnings do not clear `valid`, but they do
block any mainnet claim (S-13 §3.7).

See also [GETTING-STARTED.md](GETTING-STARTED.md) for the commands
that produce these artefacts, and [FAQ.md](FAQ.md) for the blunt
version.

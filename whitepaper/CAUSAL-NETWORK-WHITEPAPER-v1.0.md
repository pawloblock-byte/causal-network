# Causal Network

## A Substrate-Agnostic, Self-Replicating Causal Lattice with Proof-Gated Evolution

**Technical Whitepaper and Formal Constitution — Version 1.0.0**

---

### Abstract

Most distributed ledgers bind their identity to an execution environment: a chain, a
virtual machine, a set of servers, a company, a ticker. When the environment changes, the
ledger either forks or dies. This paper specifies a protocol whose identity is a digest of
its rules rather than a description of its hardware, and whose evolution is gated by proof
rather than by vote.

The design rests on nine constitutional articles: identity independence, substrate
independence, rule non-monopoly, ownership freedom, fixed supply, proof-gated change, no
single point of failure, transparency, and historical compatibility. Each article is
stated as a predicate over states, implemented as an executable check, and exercised by a
named test. Articles that could not be made checkable were removed rather than kept as
rhetoric.

The contribution is not a new consensus mechanism. It is a discipline: a small immutable
core, a mechanically evaluated gate for changes to that core, a substrate transition
protocol that must preserve the state root, and a set of survival benchmarks that must be
published with their limits attached.

Version 1.0.0 is a specification plus a deterministic reference implementation. It is not
deployed, not audited, and not an investment. Section 14 lists, in detail, what it does
not claim.

---

## 1. The problem, stated precisely

A network is usually called "decentralised" when it has many nodes. That is a statement
about topology, not about survival. The interesting question is different:

> If every server, company, and jurisdiction currently running this network disappeared,
> what exactly would remain, and could strangers rebuild it from that?

For most systems the honest answer is: a specification, maybe a Git repository, and a
community. For most systems that is enough, because they are not claiming more. The claim
worth engineering is narrower and harder:

> Identity does not depend on any particular execution environment, and any transition to
> a new environment must prove that it preserved state, rights, and rules.

This paper takes that sentence as the objective and builds backward from it. Note what it
does not say: it does not say the network cannot be destroyed, and it does not say any
medium can run it. Those claims are unprovable, and a design that depends on them is a
design that lies.

### 1.1 Three questions that are usually conflated

| Question | Correct answer | Common wrong answer |
| --- | --- | --- |
| Is this transition valid under the rules? | a state predicate | "the majority signed it" |
| Is this ordering consistent with causality? | the happens-before DAG | "the timestamp says so" |
| Has the network finalised this history? | a quorum certificate | "my node accepted it" |

Valid, causally consistent, and final are three different properties. A system that
answers only one of them is unsafe in a way that is easy to miss until it is expensive.

---

## 2. Constitutional articles

Nine articles, each with a predicate, a test, and a non-claim. The full text is in
`CONSTITUTION.md`; the operative summaries follow.

| Id | Article | Predicate | Non-claim |
| --- | --- | --- | --- |
| C-1 | Identity independence | `protocol_id(a) = protocol_id(b) ∧ state_root(a) = state_root(b) ∧ rights(a) ⊆ rights(b)` | does not preserve availability |
| C-2 | Substrate independence | `apply` is a pure function of `(state, event)` | a substrate that cannot hold the state is out of scope |
| C-3 | Rule non-monopoly | no op's effect depends on balance except value and fees | wealth still moves markets |
| C-4 | Ownership freedom | no burn, decay, expiry, or freeze of balances | does not guarantee price |
| C-5 | Fixed supply | `released + locked = 10^15` atoms, always | says nothing about distribution |
| C-6 | Proof-gated change | `Accept(P) = Verify(Q) ∧ Preserve(H) ∧ Compatible(C)` | a proof is only as good as its statement |
| C-7 | No single point | `D(N) ≥ 0.60` with published inputs | reduces correlated failure, does not remove it |
| C-8 | Transparency | verification is a pure function of public bytes | protocol transparency ≠ user transparency |
| C-9 | Historical compatibility | append-only log; `rights` monotone under transition | key loss remains a real risk |

The articles are ordered by dependency: C-2 makes C-1 possible, C-6 protects C-3…C-5, and
C-9 makes the whole thing auditable after the fact.

---

## 3. Architecture: nine layers

```
L9  Economic            CU · gas · fees · ownership
L8  Universal app       contracts · compute · storage · services
L7  Replication         redundancy · recovery · reconstruction · migration
L6  Security            cryptography · isolation · threat detection
L5  Proof & verification formal proofs · invariants · checkers
L4  Causal consensus    ordering · finality · state agreement
L3  Causal identity     identity invariants · state continuity
L2  Abstract causal model states · relations · transitions · constraints
L1  Substrate interface silicon · optical · biological · quantum · future
```

The layers exist to keep four things apart that are usually entangled: **identity**,
**agreement**, **verification**, and **money**. The economic layer cannot amend the core;
the application layer cannot rewrite identity; the consensus layer cannot overrule the
proof gate.

A layer boundary is real only if crossing it is detectable. Concretely: L9 events cannot
change constants; L8 code cannot call into L2 internals; L4 cannot declare a state final
without an L5-verifiable certificate.

---

## 4. The causal kernel

The kernel is a total function:

```
K = (S, R, T, I, V)
apply : S × E → S ∪ {⊥}
```

with `S` the reachable states, `R` the causal relation, `T` the transition rules, `I` the
invariants, and `V` the verification procedure. `⊥` is a refusal that leaves the state
untouched — refusal is never a partial write.

### 4.1 State

```
s = (accounts, nonces, released, locked, escrow, epoch, base_fee,
     genesis_time, last_attested, substrate, protocol_id, rights,
     changes, network_manifest, events)

state_root = sha256("state:" || canonical({
    accounts_merkle, released, locked, escrow,
    epoch, base_fee, rights, protocol_id }))
```

The substrate name is excluded from the state root on purpose. If it were included, no
substrate migration could ever preserve identity, and C-1 would be unimplementable rather
than merely hard.

### 4.2 Causality

An event names a non-empty set of parent digests. Happens-before is the transitive
closure. Events with no ancestor relation are concurrent, and concurrency is preserved
rather than resolved by an appeal to a clock nobody owns.

This is the part most "causal" designs get wrong: they treat every earlier timestamp as a
cause. Time order is not causal order. Two independent payments are not causes of each
other just because one arrived first in a log.

### 4.3 Transition example

```
transfer(sender, recipient, amount, gas):
    fee  = gas × base_fee
    cost = amount + fee
    require nonce(sender) = expected
    require balance(sender) ≥ cost
    sender    ← sender − cost
    recipient ← recipient + amount
    escrow    ← escrow + fee
    base_fee  ← clamp(base_fee ± base_fee/8, 1, 1000)
```

`escrow` is value that exists but is not spendable. It stays inside `released`, so the
supply identity `sum(balances) + escrow = released` holds at every step.

---

## 5. Identity and substrate migration

Identity is the digest of the rule set:

```
protocol_id = sha256("protocol:" || canonical(constant_block))
genesis_id  = sha256("genesis:"  || canonical(protocol_id, allocation, schedule))
```

A transition `a → b` is admissible iff `protocol_id` is unchanged, `state_root` is
unchanged, every right survives, history replays byte-identically, and no new authority
appears. The CSTP protocol (`specs/05-cstp.md`) runs eight stages and emits a continuity
certificate. A failed migration leaves the source substrate running; there is no
destructive cut-over.

This is where the design earns its title. "Substrate-agnostic" is not a promise that the
protocol will run on a quantum computer. It is the claim that the protocol's identity is
insulated from the answer to that question, so that the answer can change without the
network becoming a different network.

---

## 6. Consensus

Validators have weight 1. There is no stake, no delegation, and no balance input anywhere
in the consensus path. Quorum is `floor(2M/3) + 1`, so for ten validators, seven.

At most one certificate can exist per height: two would require two sets of seven, which
intersect, which yields a provable equivocator. The proof is a `(height, rootA, rootB,
sigA, sigB)` tuple anyone can check. Equivocation halts that validator's participation; it
does not slash a balance, because balance penalties are forbidden by C-4.

Liveness is not promised. A partition below quorum halts finality on both sides, which is
always preferable to two final histories. The honest weakness of equal weight is Sybil
resistance: it must come from an admission process, not from money, and a set of ten
processes on one laptop is one validator in a costume. The independence index exists to
measure exactly that.

---

## 7. Proof-gated evolution

```
Accept(P) = Verify(Q) ∧ Preserve(H) ∧ Compatible(C)
```

A package declares its assumptions, its claims over all nine articles, its proof artefact
with two independent verifier transcripts, its historical compatibility replay, and an
authority statement. The gate evaluates six rules and returns a verdict with a stable rule
id. There is no vote, no council, no founder key, and no emergency override.

Three outcomes:

| Class | Treatment |
| --- | --- |
| Contradicts an article | deterministic refusal |
| Proves preservation | admissible under declared transition rules |
| Cannot be proven | may not enter the kernel; may live outside it |

The third row is the one that makes the design honest. Most real changes are undecidable
in practice. A gate that pretends otherwise either blocks everything or rubber-stamps.
This one keeps unproven changes outside the constitutional core, where they can still be
useful and cannot quietly rewrite the rules.

**Known hole, stated plainly:** the gate is only as good as the formal statement of the
articles and the independence of the verifiers. If one organisation owns both the
specification and the checkers, it owns the protocol in fact while claiming otherwise.
That is why verifier independence is normative, not advisory.

---

## 8. Time

Three clocks, never confused:

```
logical   : 1 + max(parent.logical_time)        ordering, conflict resolution
physical  : median of ≥ quorum timestamps        epoch gates, drift ≤ 120 s
release   : index into the frozen schedule       tranche release
```

Activity is not a clock. A million transactions in a minute do not advance a year. A quiet
month does not delay one. If physical time cannot be established, issuance halts: a missed
tranche is a delay, while a tranche released on a guess is a permanent accounting error,
and burning is forbidden so it cannot be corrected later.

---

## 9. Security

The claim is narrow and testable: no single compromised component is sufficient to rewrite
the rules, break the supply identity, or force two conflicting finals.

| Threat | Defence | Residual risk |
| --- | --- | --- |
| Economic capture | no stake weight, no governance opcode | markets still concentrate |
| Software compromise | formal verification, independent implementations | shared dependencies |
| Quantum adversary | algorithm tags, pluggable signatures, CSTP | v1.0 ships no PQ signature |
| Data corruption | Merkle roots, checksums, replicas | corruption below the checksum layer |
| Partition | halt rather than fork | liveness |
| Physical destruction | erasure coding, geographic independence | regional catastrophe |
| Superintelligent adversary | capability-limited interfaces, proof gate | root on enough machines still wins |

Post-quantum readiness is designed in as an adapter slot (`ML-KEM-768`, `ML-DSA-65`,
`SLH-DSA`) and honestly not implemented in v1.0. The shipped key scheme is an HMAC
demonstrator, labelled as such in the artefact and in every guide, because a demo that
pretends to be production crypto is how people lose money.

---

## 10. Economics

One asset, three accounting concepts: **Causal Unit** (the only money), **Causal Gas** (a
metered work unit), **Resource Credit** (a receipt for supplied resources).

```
MAX_SUPPLY = 10 000 000 CU = 10^15 atoms
released + locked = MAX_SUPPLY           at every state
schedule   : years 0, 4, 8, 16, 32, 64, 128 → 1M, 2M, 2M, 1.5M, 1.5M, 1M, 1M CU
genesis    : infrastructure 300k · liquidity 250k · continuity 250k · contributors 200k
fees       : redistribution, never burn; sum(balances) + escrow invariant
```

Fees route to resource providers; with no providers in v1.0 they accumulate in escrow,
still inside `released`. Nothing is destroyed. The continuity fund is a bounded
maintenance budget with pre-committed disbursement rules, not a treasury.

Fixed supply plus no burn means the effective supply is a constant, not a function of
usage. That rules out deflationary fee markets by design. It is a choice, stated as one:
the alternative is legitimate and belongs to a different protocol with a different
`protocol_id`.

---

## 11. Rights, privacy, access

Rights are a layer of their own, monotone under transition: ownership, data ownership,
access, delegation, responsibility transfer, continuity, proof-of-ownership. Losing a
device must not transfer an asset; recovery is multi-path and non-custodial, with each
path's failure mode published.

Privacy is limited and described as limited. The chain is public because independent
verification is constitutional. Personal data is never required to verify state. Payload
confidentiality belongs to the application layer, and permanent publication is a property
of the log, not a bug to be patched later.

Access has five levels, and the Basic level must work on a cheap phone over a slow link.
Usability is treated as a security property: hidden fees, truncated addresses, and
premature "confirmed" labels are attacks, not inconveniences.

---

## 12. Independence and survival benchmarks

```
D(N) = exp( Σ_d w_d · ln max(x_d, ε) ),   x_d = 1 − HHI_d
weights: R .25 · S .30 · C .15 · G .20 · I .10
```

A geometric mean, so a collapsed dimension collapses the index. The CLI refuses to print
`D` without its raw inputs, because a number without inputs is marketing.

Eight benchmarks:

| Id | Test | Pass condition |
| --- | --- | --- |
| T1 | Node extinction | recoverable while ≥ k shards survive |
| T2 | Network partition | no split finalises twice |
| T3 | Cryptographic failure | semantics survive a hash swap |
| T4 | Economic concentration | zero authority operations at 90% holding |
| T5 | Substrate migration | same root, same rights, no new authority |
| T6 | Adversarial intelligence | every out-of-role action refused |
| T7 | Recovery from history | all roots reproduced from the log |
| T8 | Long-term compatibility | old logs replay; unknown kinds refused |

Every report carries its attack model, assumptions, results, evidence, limits, failures,
and fixes. A result without limits is a specification violation.

---

## 13. Roadmap

| Phase | Deliverable | Gate to next phase |
| --- | --- | --- |
| 0 | Mathematical specification | nine articles as predicates; kernel defined |
| 1 | Formal verification | proofs for state transition safety; conformance corpus |
| 2 | First implementation | deterministic node, consensus, causal log |
| 3 | Replication & recovery | T1, T7 pass on real hardware |
| 4 | Economic protocol | supply, schedule, fees, distribution tests |
| 5 | Security & audit | external review; T3, T6 extended |
| 6 | Public mainnet | independence ≥ 0.60 published; incident process |
| 7 | Cross-substrate research | CSTP demonstrated on a second medium |

Phase 0 and part of Phase 1 are what this repository contains. Everything else is
explicitly not done. A roadmap that claims phases are complete when they are not is worse
than no roadmap.

---

## 14. What this does not claim

- The network is not immortal and cannot make destruction impossible.
- Not every physical system can host it; substrates that cannot hold the state cannot run the rules.
- A proof does not make a change safe; it makes it provable relative to a statement.
- Holding 90% of the supply still buys market power, just not rule power.
- No price prediction, no guaranteed appreciation, no "trustless" marketing.
- v1.0 has no live network, no audit, no post-quantum signatures, no P2P transport, no
  wallet GUI, and no mainnet deployment.
- The benchmark suite is a model-level simulation, not a geographically distributed
  experiment.

These are stated in the same document as the design because a document that only lists
strengths is not a specification; it is a pitch.

---

## 15. Repository map

```
CONSTITUTION.md              the nine articles, with predicates and tests
specs/00-constants.md        every normative number
specs/01-kernel.md           state, events, transitions, verification
specs/02-identity.md         protocol_id, genesis_id, continuity certificates
specs/03-consensus.md        equal weight, quorum, three operating modes
specs/04-proof-gated-evolution.md   the gate and its six rules
specs/05-cstp.md             substrate transition protocol
specs/06-security.md         threat model and cryptographic agility
specs/07-economics.md        supply, schedule, fees, distribution
specs/08-time.md             three clocks and halt-on-uncertainty
specs/09-rights.md           rights, privacy, recovery
specs/10-access.md           five access levels
specs/11-survival-benchmark.md      the eight tests
specs/12-independence-index.md      D(N), weights, limits
specs/13-cli-reference.md    command contract and exit codes
reference/causal/            deterministic Python kernel + CLI
reference/tests/             34 conformance tests
site/                        static website, no external requests
docs/guides/                 user, operator, developer, glossary, FAQ
```

Read order for a cryptographer: `SPECS 00 → 01 → 04 → 03 → 05`, then the tests.
Read order for a newcomer: `README → site/index.html → docs/guides/GETTING-STARTED.md`.

---

## 16. Closing

The difference this paper cares about is small and load-bearing:

> From "a network that cannot be destroyed"
> to "a network whose identity does not depend on any particular execution environment,
> and which can prove that its transitions preserved its own rules".

The first is a claim nobody can verify. The second is an engineering programme that can
start today, fail visibly, and improve. Everything in this repository is written to be on
the correct side of that difference.

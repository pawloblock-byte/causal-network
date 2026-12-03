# Operator Guide

You are about to operate a node of Causal Network v1.0. Before
anything else, read §1. It may describe something smaller than
what you expected, and that is the point.

## 1. What "running a validator" means in v1.0

v1.0 ships a **deterministic simulator with quorum certificates**,
not a production consensus network (S-13 §4). Concretely:

- There is no daemon to start, no port to open, no peer to dial
  and no gossip layer. The CLI contract in S-13 §1 contains no
  command that launches a long-running node, and this guide will
  not invent one.
- A validator, in this build, is a **member of a validator set
  you configure**, whose votes you feed to the simulator through
  `causal epoch` and whose behaviour you exercise through
  `causal bench`.
- Every validator has weight 1. Weight is a constitutional
  constant, not a setting you can tune (S-00 §4, C-3).

So operating means: configuring a set, proving you can reach
quorum honestly, proving you halt when you cannot, and publishing
the evidence. It does not mean earning fees from strangers.

What you are operating is a rehearsal of the rules. Treat any
uptime number you measure as a property of your machine, not of
a network.

## 2. Quorum: two thirds plus one, equal weight

`QUORUM` is 2/3 + 1 of the validator set, and `VALIDATOR_WEIGHT`
is 1 for every member (S-00 §4). The CLI condition is `K > 2M/3`
(S-13 §3.5). Minimal conforming values:

| Validators M | 2M/3 | Minimum K | Tolerated absent |
| --- | --- | --- | --- |
| 4 | 2.67 | 3 | 1 |
| 5 | 3.33 | 4 | 1 |
| 6 | 4.00 | 5 | 1 |
| 7 | 4.67 | 5 | 2 |
| 8 | 5.33 | 6 | 2 |
| 9 | 6.00 | 7 | 2 |
| 10 | 6.67 | 7 | 3 |

`MIN_VALIDATORS` is 4: below four members, finality halts rather
than proceeding with a set too small to be interesting (S-00 §4).

Equal weight has one consequence you must internalise: **one
operator running ten nodes is ten validators**, and can carry a
quorum alone. Weight cannot be bought, so the only defence is
that those ten nodes must not be independent in the index sense —
which is why §6 exists and why a ten-replica single-operator
network must score no better than one replica
(`test_independence_detects_collusion`, C-7).

One quorum certificate per height is the finality rule. Two
conflicting certificates at the same height are not a race to be
resolved by seniority; they are a **provable fault** (S-00 §4).
Preserve both, publish both, and do not delete the evidence.

## 3. Your time attestation duty

Issuance is gated on time, and time is gated on you. The
mechanism (S-00 §5, S-08):

- Physical time is the **median of at least a quorum of attested
  substrate timestamps**.
- `MAX_DRIFT` is 120 s: an attestation outside that band around
  the median is not usable.
- `TS_WINDOW` is 900 s, the median-time rule for event
  timestamps.
- `ISSUANCE_HALT_ON_NO_TIME` is true. No quorum, no issuance.

The command surface is:

```
$ causal epoch --chain chain.json \
    --attested-unix 1790000000 \
    --attestations 3 --validators 4
```

Three duties follow.

1. **Attest honestly.** Timestamps come from your substrate, not
   from your optimism. A coordinated lie about time moves
   issuance; that is the single most valuable thing an operator
   can steal, which is why it needs a quorum.
2. **Halt rather than estimate.** If you cannot assemble `K >
   2M/3` attestations inside the drift band, the correct action
   is to accept exit 3 with `refused: S08-time-uncertain`
   (S-13 §3.5). There is no "close enough" path, and faking an
   attestation to unblock a release is the one failure mode this
   design treats as unforgivable.
3. **Report the halt.** A halt is a fact about the world, not a
   configuration error to hide. Log the timestamp you had, the
   attestations you held, and the median you computed.

Issuance is all-or-nothing per epoch: either the cap is reached
and the whole increment is released, or nothing is released and
the epoch stays where it was. Partial issuance does not exist.

## 4. The three network modes

v1.0 has no transport, so these modes describe how you *model*
the network in the simulator and what you must do if a real
deployment ever resembles them. The obligations are already
normative.

### 4.1 Normal

Quorum reachable, attestations inside the drift band.

- Finalise one certificate per height.
- Advance the epoch only when the schedule's next cap is reached
  and `K > 2M/3` attestations agree.
- Publish `causal verify --json` output as your evidence, not a
  screenshot of `state`.

### 4.2 Partition

Two or more groups, neither holding a quorum.

- **May** order and finalise non-issuance operations locally.
- **Must not** claim global finality (S-00 §5, S-03 §5).
- **Must not** advance the epoch. Issuance stops for everyone,
  including the larger side, until the partition heals and a
  quorum attests time again.
- **Must** treat two certificates at one height as a fault to be
  proven, not a preference to be settled (S-00 §4).

The asymmetry is deliberate: liveness is negotiable, the supply
record is not.

### 4.3 Total outage

No quorum at all, or no machine.

- No finality, no issuance, no new authority. State is frozen at
  the last valid root.
- **Must** resume by replaying the append-only log from genesis,
  which reproduces every historical state root (C-9a).
- **Must not** rewrite, prune or "repair" history to make the
  restart cheaper.
- **Must not** invoke an emergency override. There is none, and
  a situation that seems to need one is a design defect to be
  documented (C-10).

| Mode | Finality | Issuance | Correct posture |
| --- | --- | --- | --- |
| Normal | Yes, one cert per height | Yes, if cap reached and K suffice | Attest, finalise, publish |
| Partition | Local ordering only, no global claim | No | Halt issuance, preserve evidence |
| Total outage | None | No | Replay from genesis, change nothing |

## 5. Independence: the checklist

C-7 says a ten-replica single-datacenter network is not
distributed. The measured form is the Causal Independence Index
`D(N)` (S-12), and claims about resilience are forbidden unless
`D(N)` is published **with its raw inputs** (S-00 §6). Printing a
number without inputs is a specification violation (S-13 §3.10).

Describe your network as a config:

```json
{"operators": [
  {"id": "op-1", "domain": "eu-west",
   "energy": "grid-a", "software": "impl-a",
   "storage": "ssd"},
  {"id": "op-2", "domain": "us-east",
   "energy": "grid-b", "software": "impl-b",
   "storage": "hdd"}
]}
```

Then:

```
$ causal independence --config network.json --json
```

Output contains `D` in `[0,1]`, five sub-indices labelled
`R, S, C, G, I`, the weights used, and the raw Herfindahl inputs
so a reviewer can redo the arithmetic by hand (S-13 §3.10).

Checklist before you claim anything:

| Dimension | Requirement | How to fail it |
| --- | --- | --- |
| Domains | At least 3 distinct (MIN_DOMAINS) | Three racks in one building |
| Operators | At least 4 distinct (MIN_OPERATORS) | Four nodes, one person, one shell |
| Implementations | At least 2 distinct (MIN_IMPLEMENTATIONS) | Every node runs the same binary |
| Energy | Distinct supply paths | One grid, one generator, one breaker |
| Storage | Distinct media and failure domains | One NAS, one snapshot policy |

Then two rules for reporting:

1. Publish `D` with the config that produced it. `D ≥ 0.60`
   (D_FLOOR) is the floor for any "production-ready" phrasing
   (S-00 §6); below it, describe the network without adjectives.
2. Recompute after every topology change. Independence is a
   property of the current graph, not of the day you measured it.

## 6. Monitoring the eight survival benchmarks

The eight Causal Survival Benchmarks are defined in S-11 and run
with:

```
$ causal bench --out reports/ --json
```

The run writes one JSON report and one Markdown report per test,
plus `index.json` (S-13 §3.11). Read `index.json` first; the eight
entries name the tests and point at their reports. Do not
paraphrase benchmark names in your own dashboards — copy them, so
that a report and a spec can be compared line by line.

Every per-test report contains the same seven fields. Use them as
your monitoring checklist:

| Field | What you check |
| --- | --- |
| Attack model | Is this the threat you think you are exposed to? |
| Assumptions | Would any assumption fail in your deployment? |
| Measured results | Numbers, not adjectives |
| Evidence artefacts | Files you can hand to a reviewer |
| Limits | What the test cannot show |
| Failure points found | Named, not summarised away |
| Proposed fixes | Owned by someone |

A monitoring routine that survives contact with reality:

1. Run `bench` on a fixed cadence and keep every report.
2. Diff `index.json` between runs. A metric that moves without a
   code change is either noise or news; find out which.
3. Re-run any test whose assumptions changed — new kernel, new
   storage, new host.
4. Publish failures with the same prominence as passes. A
   benchmark suite that only ever reports success is a marketing
   artefact.
5. Never edit a report after the fact. Append a new run.

## 7. What you are NOT running

Be precise about this when you talk to anyone about your node.

- **Not a P2P network.** No transport, no gossip, no peer
  discovery (S-13 §4).
- **Not production consensus.** A deterministic simulator with
  quorum certificates, not a live BFT deployment.
- **Not a database.** No persistent store, no pruning policy, no
  compaction; your chain is a file you copy.
- **Not an RPC service.** No HTTP or JSON-RPC surface beyond the
  CLI contract.
- **Not a wallet.** No GUI, no address book, no balance display
  beyond `causal state`.
- **Not mainnet.** Nothing is deployed anywhere, and CU has no
  price.
- **Not cryptographically production-grade.** Keys are the
  labelled HMAC-SHA256 demonstrator; production must bind a
  post-quantum adapter, ML-DSA-65 or later (S-13 §3.3, S-06).
- **Not bonded.** There is no stake to lose and no slashing rule
  in the v1.0 contract. Misbehaviour is proven and published, not
  punished by confiscation.

Any sentence that implies otherwise — that the build is deployed,
reviewed by an outside party, trading, or production-ready — is a
claim you cannot support with this build, whatever your machine is
doing.

## 8. Reporting an incident

1. Capture `causal verify --chain FILE --json` before touching
   anything. It is your only trustworthy snapshot.
2. Preserve raw artefacts: chain file, attestations, timestamps,
   `index.json`.
3. State the mode from §4 that applied, and the exact refusal id
   if one was printed.
4. Publish the failure points the benchmarks named, including the
   ones that flatter nobody.
5. Do not propose a fix that requires an override (C-10). If the
   honest answer is "this needs a constitutional change", write
   the change package (S-04) and let the gate decide.

Related reading: [USER-GUIDE.md](USER-GUIDE.md) for fees and
recovery, [DEVELOPER-GUIDE.md](DEVELOPER-GUIDE.md) for the kernel
and change packages, [GLOSSARY.md](GLOSSARY.md) for vocabulary,
[S-00 §4–§6](../../specs/00-CONSTANTS.md) for the constants quoted
above, and [S-13](../../specs/13-cli-reference.md) for the command
surface.

# Causal Network

**A substrate-agnostic causal lattice with proof-gated evolution.**
Version 1.0.0 — specification + deterministic reference implementation.

> Status: research artefact. Not deployed. Not audited. Not an investment.
>
> Documentation site: https://pawloblock-byte.github.io/causal-network/
> See [SECURITY.md](SECURITY.md) before running anything.

---

## What this is

A protocol whose identity is a digest of its rules, not a description of its hardware.
Nine constitutional articles are each stated as a predicate, implemented as an executable
check, and exercised by a named test. Changes to the core are admitted only by proof, never
by vote. Moving to a new execution medium requires reproducing the state root exactly.

The claim is deliberately narrow:

> The network's identity does not depend on any particular execution environment, and any
> transition can prove that it preserved state, rights, and rules.

It does **not** claim that the network cannot be destroyed. Nothing can prove that, and the
documents say so where it matters.

## Read it

- Website: <https://pawloblock-byte.github.io/causal-network/>
- Library (26 documents): <https://pawloblock-byte.github.io/causal-network/docs/>
- Whitepaper: [whitepaper/CAUSAL-NETWORK-WHITEPAPER-v1.0.md](whitepaper/CAUSAL-NETWORK-WHITEPAPER-v1.0.md)

## Quick start

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e reference/

causal digest                          # protocol + genesis identifiers
causal init --out chain.json           # deterministic genesis
causal keygen --out key.json           # demonstration key (NOT secure)
causal verify --chain chain.json       # replay + nine invariants
causal bench --out reports/            # eight survival benchmarks
```

Tests:

```bash
cd reference && python3 -m pytest -q     # 34 conformance tests
```

## The nine articles

| Id | Article | Enforced by |
| --- | --- | --- |
| C-1 | Identity independence | `protocol_id` + state-root equality across transitions |
| C-2 | Substrate independence | kernel is a pure function of `(state, event)` |
| C-3 | Rule non-monopoly | equal validator weight; no governance opcode |
| C-4 | Ownership freedom | no burn, decay, expiry, or freeze |
| C-5 | Fixed supply | `released + locked = 10^15` atoms, always |
| C-6 | Proof-gated change | six-rule gate, two independent verifiers |
| C-7 | No single point of failure | independence index `D(N)` with published inputs |
| C-8 | Transparency | verification is a pure function of public bytes |
| C-9 | Historical compatibility | append-only log; rights monotone |

The executable checks are named `I1`…`I9` and map one-to-one to C-1…C-9.
Full text: [CONSTITUTION.md](CONSTITUTION.md).

## Numbers

- Maximum supply: **10,000,000 CU** = 10^15 atoms, fixed.
- Issuance: years 0, 4, 8, 16, 32, 64, 128 → 1M, 2M, 2M, 1.5M, 1.5M, 1M, 1M CU.
- Genesis: infrastructure 300k · liquidity 250k · continuity 250k · contributors 200k.
- Quorum: strictly more than 2/3, equal weight per validator, minimum 4 validators.
- Fees: redistribution only, never burned.
- Governance: zero token-based authority.

## Repository map

```
CONSTITUTION.md        nine articles, predicates, tests, non-claims
whitepaper/            the v1.0 paper
specs/                 S-00 … S-13, normative
reference/causal/      Python kernel, proof gate, CSTP, benchmarks, CLI
reference/tests/       conformance suite
site/                  static site (no external requests), generated docs library
tools/build_site.py    site generator; CI fails if site/ is stale
docs/guides/           getting started, user, operator, developer, glossary, FAQ
formal/tla/            TLA+ model of quorum safety (not machine-checked here)
```

## Honest limits of v1.0

- No peer-to-peer networking, no live consensus daemon, no database, no RPC, no wallet GUI.
- No mainnet, no audit, no external review.
- The shipped key scheme is an **HMAC-SHA256 demonstrator**, labelled insecure everywhere.
  Production must bind a post-quantum adapter (ML-DSA-65 or later).
- Benchmarks are model-level simulations, not geographically distributed experiments.
- No proofs are machine-checked in this repository; a Lean/TLA+ port is Phase 1 work and
  is listed as such.

## Licence

MIT. See [LICENSE](LICENSE).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). The short version: an unproven change can be
discussed, tested, and published — it cannot enter the kernel.

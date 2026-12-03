# S-00 — Canonical Constants (Normative)

Status: **Normative**. Every document, implementation, and test in this repository MUST agree with
this file. If any other file disagrees, this file wins and the other file is a bug.

Protocol name: `causal-network`
Protocol version: `1.0.0`
Specification digest: computed by `causal digest` and embedded in every build artefact.

---

## 1. Units and integer arithmetic

The protocol never uses floating point for value. All amounts are integers.

| Symbol | Meaning | Value |
| --- | --- | --- |
| `ATOM` | smallest indivisible unit | 1 |
| `CU` | displayed unit, Causal Unit | 10^8 atoms = 100 000 000 |
| `MAX_SUPPLY_CU` | constitutional maximum supply | 10 000 000 CU |
| `MAX_SUPPLY_ATOMS` | `MAX_SUPPLY_CU * 10^8` | 1 000 000 000 000 000 |
| `GAS_UNIT` | metering unit for computation | integer, 1 gas = 1 abstract step |

Rationale: 10^7 CU × 10^8 = 10^15 atoms, which fits in a signed 64-bit integer with three orders of
magnitude of headroom. No implementation may represent balances in binary floating point.

## 2. Supply and issuance

`MAX_SUPPLY_ATOMS` is the only supply number in the system. It is the sum of two disjoint sets:

```
released + locked = MAX_SUPPLY_ATOMS          (Invariant I5, at every state)
```

Nothing is ever minted outside the issuance schedule below, and no unit is ever destroyed
(Invariant I4: no burn, no decay).

### 2.1 Issuance schedule (frozen)

`epoch` is measured in years from genesis. Values are cumulative caps, not intervals.

| Release epoch (year) | Amount released (CU) | Cumulative cap (CU) |
| --- | --- | --- |
| 0 (genesis) | 1 000 000 | 1 000 000 |
| 4 | 2 000 000 | 3 000 000 |
| 8 | 2 000 000 | 5 000 000 |
| 16 | 1 500 000 | 6 500 000 |
| 32 | 1 500 000 | 8 000 000 |
| 64 | 1 000 000 | 9 000 000 |
| 128 | 1 000 000 | 10 000 000 |

Properties that MUST hold:

1. The seven caps sum to exactly `MAX_SUPPLY_CU`.
2. Caps are monotonically non-decreasing.
3. The list is a fixed-length array of seven entries in the kernel; it is not data that can be
   edited by a transaction, a vote, or an operator.
4. Release is gated by epoch advancement (see S-08), never by transaction volume, block count, gas
   burned, or any other activity proxy.

### 2.2 Genesis allocation (frozen in this revision)

| Bucket | Purpose | Amount (CU) | Share |
| --- | --- | --- | --- |
| `infrastructure` | Independent operators bootstrapping the physical layer | 300 000 | 30 % |
| `liquidity` | Initial market-making inventory, held in segregated custody | 250 000 | 25 % |
| `continuity` | Network continuity fund, disbursed only by pre-committed rules | 250 000 | 25 % |
| `contributors` | Users and technical contributors, vested by verified contribution | 200 000 | 20 % |
| **Total** | | **1 000 000** | **100 %** |

None of these buckets carries protocol authority. Holding any of them grants no vote, no veto, no
rule-change right, and no priority in consensus or fee markets (Invariants I3, I4).

## 3. Fees and gas

| Parameter | Symbol | Value |
| --- | --- | --- |
| Minimum base fee | `BASE_FEE_MIN` | 1 atom per gas |
| Maximum base fee | `BASE_FEE_MAX` | 1 000 atoms per gas |
| Base-fee adjustment factor | `BASE_FEE_DENOM` | 8 (target block fullness 50 %) |
| Fee destination | `FEE_ROUTING` | 100 % to resource providers, pro rata to metered work |
| Burn allowance | `BURN_ALLOWED` | 0 |

Fees are **transfers, not destruction**. The sum over all accounts is invariant under any fee
operation (Invariant I4/I5). A fee that cannot be routed to a provider is held in
`escrow_fees` and stays in `released`.

## 4. Consensus parameters

| Parameter | Symbol | Value | Note |
| --- | --- | --- | --- |
| Quorum threshold | `QUORUM` | 2/3 + 1 of validator set | equal weight per validator |
| Validator weight | `VALIDATOR_WEIGHT` | 1 | independent of balance, always |
| Minimum validators | `MIN_VALIDATORS` | 4 | below this, finality halts |
| Finality rule | — | one quorum certificate per height | conflicting certificates are a provable fault |
| Max clock drift | `MAX_DRIFT` | 120 s | applies to substrate attestations |
| Timestamp window | `TS_WINDOW` | 900 s | median-time rule |

Validator membership is not purchasable. `VALIDATOR_WEIGHT = 1` is a constitutional constant, not a
parameter, and no state field may make it a function of balance.

## 5. Time

| Parameter | Symbol | Value |
| --- | --- | --- |
| Logical clock | `LOGICAL` | Lamport counter + causal DAG depth |
| Physical clock source | `PHYSICAL` | median of ≥ quorum attested substrate timestamps |
| Issuance clock | `RELEASE` | epoch index from the frozen schedule, advanced only by S-08 rules |
| Halt-on-uncertainty | `ISSUANCE_HALT_ON_NO_TIME` | true |

If physical time cannot be established within `MAX_DRIFT`, epoch advancement and release stop. The
network may continue to order and finalise non-issuance operations in local mode, but it MUST NOT
claim global finality (see S-03 §5).

## 6. Substrate and independence

| Parameter | Symbol | Value |
| --- | --- | --- |
| Minimum independent domains | `MIN_DOMAINS` | 3 |
| Minimum implementations | `MIN_IMPLEMENTATIONS` | 2 |
| Minimum independent operators | `MIN_OPERATORS` | 4 |
| Independence index floor for "production-ready" claim | `D_FLOOR` | 0.60 |

Claims about resilience are forbidden unless the measured `D(N)` is published together with the raw
inputs (S-12).

## 7. Identifiers

| Identifier | Definition |
| --- | --- |
| `protocol_id` | `sha256(canonical(CONSTITUTION.md) || canonical(this file) || canonical(spec set))` |
| `genesis_id` | `sha256(protocol_id || canonical(genesis_allocation) || canonical(issuance_schedule))` |
| `state_root` | Merkle root over sorted `(address, balance)` pairs, domain-tagged `"state:"` |
| `event_id` | `sha256("event:" || parent_ids || payload_digest)` |
| `change_id` | `sha256("change:" || canonical(change_package))` |
| `certificate_id` | `sha256("cert:" || chain_of_transition_digests)` |

All hashes are SHA-256 in the reference implementation and are **replaceable** behind the
`HashFunction` interface (cryptographic agility, S-06 §3). Domain tags prevent cross-type
collisions and signature-replay across contexts.

## 8. What this file deliberately does not fix

The following are implementation-defined and MUST NOT be presented as constitutional:

- Transport, gossip topology, and peer discovery.
- Storage engine and pruning policy.
- Address encoding (bech32-like vs. raw hex) as long as it is injective and checksummed.
- RPC surface, beyond the CLI contract in S-13.
- The concrete post-quantum signature scheme (selected per S-06, currently an adapter slot).

Changing any of the above does not require a constitutional amendment; changing anything in §1–§7
does, and §1–§7 changes are only admissible through Proof-Gated Evolution (S-04).

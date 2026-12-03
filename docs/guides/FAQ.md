# FAQ

Fifteen questions people actually ask, answered as plainly as the
specifications allow.

## 1. Is this launched?

No. v1.0 is a reference build: a deterministic, offline program
with no networking, no database, no RPC and no mainnet (S-13 §4).
Every command prints `reference build: not for production` on
stderr by design. There is no network to join and no operators to
transact with.

## 2. Can I buy the coin?

No. A Causal Unit exists only as a number in a chain file you
created yourself. It is not listed on any venue, has no price, and
no venue could list it, because there is nothing deployed to list.
Anyone offering to sell you CU is selling you something that does
not exist.

## 3. Is it audited?

No. No audit has been published, and the demonstration key scheme
is labelled insecure on purpose (S-13 §3.3). S-04 requires
independent verifier implementations and a specification audit
before claims about the proof gate carry weight; until then, treat
every result as reproducible, not as reviewed by a third party.

## 4. What if my disk dies?

You lose whatever you did not copy. Recovery has two parts: the
key file, which restores the ability to sign, and the chain file
or event log, which restores the history. Because the log is
append-only and hash-linked, a rebuilt chain reproduces every
historical state root exactly (C-9a), so a backup of the log plus
the key is a full recovery — and nothing else is.

## 5. Why is there no governance token?

Because protocol authority cannot be bought without making the
Constitution negotiable. `VALIDATOR_WEIGHT` is fixed at 1 and the
action enum has no vote, proposal or override variant (C-3,
S-00 §4). Changes pass a proof gate rather than a poll (C-6), so a
governance token would have nothing to govern except the thing the
design forbids.

## 6. Why do validators have equal weight?

Weight proportional to balance would let capital rewrite the rules,
which C-3 forbids outright. Equal weight means a quorum counts
members, so the security question becomes "how independent are
these members" rather than "how rich is the largest one". That
question is answered by the independence index, not by a
whitepaper paragraph.

## 7. Can a government shut it down?

A government can always reach hardware inside its jurisdiction:
seize a machine, cut a network, arrest an operator. What the
design tries to make expensive is deleting the *network* —
specifications and the ability to rebuild are meant to be
independently distributed (C-7), and any copy of the log plus the
normative files can rebuild the state root. That reduces
correlated failure; it does not make anyone immune to a state, and
this documentation will not pretend otherwise.

## 8. Is the cryptography production-ready?

No. The reference build ships an HMAC-SHA256 demonstrator so the
repository runs with the standard library alone, and it labels
artefacts `"alg": "hmac-sha256-demo"` (S-13 §3.3). `verify`
reports `demo-cryptography` under `warnings`, which does not
invalidate a local chain but does block a mainnet claim.
Production must bind a post-quantum adapter — ML-DSA-65 or later
(S-06).

## 9. What does "proof-gated" actually prove?

It proves that a specific package, with its declared assumptions,
was accepted by a specific verifier against the preservation
claims it made — mechanically, with the refusing rule id printed
when it fails (C-6, S-13 §3.8). It does not prove the change is
wise, that the specification is right, or that the verifier is
correct. S-04 requires independent verifier implementations for
exactly that reason.

## 10. What is a Causal Unit worth?

Nothing, in the only sense that matters to a stranger: it has no
market, no redemption path and no counterparty. Inside a chain
file it is an exact integer with a fixed supply and a
redistribution-only fee, which is useful for reasoning about
supply and ownership. Confusing the two is the mistake this
question usually hides.

## 11. Can I run a validator and earn fees?

Not in v1.0, and not by running a daemon, because there is none
(S-13 §4). What exists is a simulator in which you configure a
validator set, produce quorum certificates and time attestations,
and run the survival benchmarks. Fees are routed to resource
providers in the state transition (S-00 §3), but there is no live
network on which to provide anything.

## 12. Does verification need the internet or a trusted party?

No. `causal verify` replays the log through the kernel with no
privileged input, no API key and no third party, and produces
identical results with networking disabled (C-8,
`test_verification_is_offline`). That is the point of publishing
the kernel and the fixture chains: you check the artefact, not the
claim about the artefact.

## 13. What happens to my balance if the network is partitioned?

Nothing happens to the balance itself: value is a function of the
log, and the log is not split by a partition. What changes is what
you may claim — local ordering may continue, but global finality
may not be asserted (S-00 §5, S-03 §5), and issuance stops because
a quorum cannot attest time. When the partition heals, replay
resolves the state; nothing needed to be frozen or clawed back.

## 14. Is my transfer private?

No. Addresses, amounts and the full event graph are in a file you
are expected to publish and verify. Verification is designed to
need no personal data (C-8), but that is a statement about what
the protocol requires, not a privacy feature: anyone holding the
chain file can read every transfer in it.

## 15. What if two validators disagree at the same height?

Then you have two quorum certificates for one height, which the
finality rule defines as a provable fault rather than a tie to be
broken (S-00 §4). The correct response is to preserve both
certificates and publish the evidence, not to pick the one you
prefer. A design that resolves such a conflict by seniority would
have reintroduced the discretionary authority C-6 removes.

More detail: [USER-GUIDE.md](USER-GUIDE.md) for ownership and
recovery, [OPERATOR-GUIDE.md](OPERATOR-GUIDE.md) for quorum and
independence, [DEVELOPER-GUIDE.md](DEVELOPER-GUIDE.md) for the
kernel, [GLOSSARY.md](GLOSSARY.md) for terms.

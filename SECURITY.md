# Security Policy

## Status of v1.0.0

This is a research artefact. It has not been audited by anyone, it runs no live network,
and it must not be used to hold value. The reference build uses a **demonstration**
HMAC-SHA256 key scheme that is trivially forgeable; it exists so the conformance suite
runs with the standard library only. Production deployments must bind a post-quantum
adapter (ML-DSA-65 / ML-KEM-768 or successors).

## Reporting a vulnerability

Open a private security advisory in the repository (Security → Advisories → Report a
vulnerability) rather than a public issue. Include:

- affected component and version/commit;
- a minimal reproduction (command sequence or failing test);
- the rule or invariant you believe is broken (for example C-5, or `G3-compatibility`);
- whether it requires a malicious operator, a malicious client, or neither.

Useful reports, in order of severity:

1. A way to break `released + locked = 10^15`.
2. A way to make two conflicting histories final.
3. A way to admit a change without the proof gate.
4. A way to make replay diverge from a recorded root.
5. A way to make `D(N)` overstate independence.

## Scope

In scope: the kernel, invariant checker, proof gate, CSTP simulator, independence index,
benchmarks, CLI contract, and the normative specs.

Out of scope for v1.0: network transport, key management, wallet UX, deployment
hardening — none of these exist yet. Reports about missing features are welcome as issues,
not advisories.

## Response expectations

This is an unfunded research project. There is no bug bounty and no SLA. Reports are
acknowledged when possible; a fix, if any, lands as a normal change with a regression test.
Do not wait for a reply before disclosing a defect that could harm users of a fork.

## Disclosure

Coordinated disclosure is preferred. If a report concerns a live deployment of a fork, say
so in the advisory and the maintainers will prioritise accordingly.

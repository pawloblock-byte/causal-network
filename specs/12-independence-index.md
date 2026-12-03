# S-12 — Causal Independence Index (Normative)

Status: Normative. Implements CONSTITUTION C-7. Reference code:
`reference/causal/independence.py`. Run: `causal independence --config net.json`.

---

## 1. Why a geometric mean

Ten replicas in one datacenter are one replica with ten names. An arithmetic average lets
that failure hide: nine good dimensions can outvote one that is zero. A weighted geometric
mean cannot be fooled that way — one collapsed dimension collapses the index, which is the
behaviour we actually want.

```
D(N) = exp( Σ_d  w_d · ln( max(x_d, ε) ) )
x_d  = 1 − HHI_d
HHI_d = Σ_i (n_i / n)²
```

with `ε = 1e-9` so that a zero dimension yields a defined, essentially zero index instead
of `-∞`.

## 2. Dimensions and weights

| Symbol | Dimension | Weight | Grouping key |
| --- | --- | --- | --- |
| R | resources | 0.25 | (energy provider, storage medium) |
| S | substrate | 0.30 | substrate class |
| C | communications | 0.15 | network provider / ASN |
| G | control | 0.20 | operating organisation |
| I | implementation | 0.10 | independent software stack |

Substrate gets the largest weight because it is the dimension the whole design exists to
generalise; control gets the second largest because control is what a regulator, an
attacker, or a founder actually exercises.

## 3. Worked examples

- 8 operators, all distinct in every dimension: `x_d = 1 − 1/8 = 0.875` for all `d`, so
  `D = 0.875`.
- 10 operators, same org, same domain, same ASN, same energy, same software: every
  `HHI = 1`, every `x_d = 0`, `D ≈ 10⁻⁹` (reported as ~0).
- 4 operators, two orgs, two domains, one implementation: control and domain are
  maximally split, implementation is not, so `D` lands in the middle. The publication
  requirement is that the raw table is printed with the number.

## 4. Presentation rules

1. Never print `D` without its inputs. The CLI refuses to.
2. Never round to a marketing integer ("99.9%").
3. Always name the floor being claimed against (`D_FLOOR = 0.60` for a
   production-readiness claim).
4. Report the effective independent pair count, because `D` over operators can still hide
   colocation clusters.

## 5. What the index does not measure

- Competence: independent and incompetent is still fragile.
- Jurisdiction: two orgs in the same legal system are less independent than the number
  suggests. Jurisdiction is a sixth dimension the config can carry but v1.0 does not weight.
- Adversary budget: an attacker who can spend enough to coerce 4 of 7 operators wins
  regardless of `D`.
- Time: independence today says nothing about independence next year.

The index is a diagnostic, not a certificate of immortality. Using it as the latter is the
exact failure mode CONSTITUTION C-0 warns about.

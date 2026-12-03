# T6 — Adversarial intelligence

**Status:** pass

## Attack model

A capable adversarial agent with full API access tries every out-of-role operation.

## Assumptions

- no agent holds unrestricted execution authority
- the kernel has no privileged caller

## Results

```json
{
  "attacks": 7,
  "refused": 7,
  "succeeded": 0
}
```

## Evidence

```json
{
  "trials": [
    {
      "attack": "unknown-event-kind",
      "refused": true,
      "rule": "E-unknown-kind"
    },
    {
      "attack": "negative-amount",
      "refused": true,
      "rule": "E-amount"
    },
    {
      "attack": "overspend",
      "refused": true,
      "rule": "E-insufficient-funds"
    },
    {
      "attack": "replayed-nonce",
      "refused": true,
      "rule": "E-nonce"
    },
    {
      "attack": "unsigned-change",
      "refused": true,
      "rule": "G2-claims-incomplete"
    },
    {
      "attack": "unsigned-migration",
      "refused": true,
      "rule": "C1-no-certificate"
    },
    {
      "attack": "epoch-without-time",
      "refused": true,
      "rule": "S08-time-uncertain"
    }
  ]
}
```

## Limits

- does not model side channels, wallet theft, or social engineering

## Failures discovered

- none

## Proposed fixes

- capability-based CLI
- no upgrade key exists to steal

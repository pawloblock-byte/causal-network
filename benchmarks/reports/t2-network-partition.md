# T2 — Network partition

**Status:** pass

## Attack model

Split the validator set into two halves that cannot communicate and try to finalise conflicting blocks.

## Assumptions

- equal weight per validator
- quorum is strictly greater than 2/3 (7 of 10)
- finality requires one quorum certificate per height

## Results

```json
{
  "conflicting_finality_cases": 0,
  "max_safe_split": 10,
  "quorum": 7,
  "scenarios": 11
}
```

## Evidence

```json
{
  "scenarios": [
    {
      "a_finalises": false,
      "b_finalises": true,
      "conflicting_finality": false,
      "quorum": 7,
      "side_a": 0,
      "side_b": 10
    },
    {
      "a_finalises": false,
      "b_finalises": true,
      "conflicting_finality": false,
      "quorum": 7,
      "side_a": 1,
      "side_b": 9
    },
    {
      "a_finalises": false,
      "b_finalises": true,
      "conflicting_finality": false,
      "quorum": 7,
      "side_a": 2,
      "side_b": 8
    },
    {
      "a_finalises": false,
      "b_finalises": true,
      "conflicting_finality": false,
      "quorum": 7,
      "side_a": 3,
      "side_b": 7
    },
    {
      "a_finalises": false,
      "b_finalises": false,
      "conflicting_finality": false,
      "quorum": 7,
      "side_a": 4,
      "side_b": 6
    },
    {
      "a_finalises": false,
      "b_finalises": false,
      "conflicting_finality": false,
      "quorum": 7,
      "side_a": 5,
      "side_b": 5
    },
    {
      "a_finalises": false,
      "b_finalises": false,
      "conflicting_finality": false,
      "quorum": 7,
      "side_a": 6,
      "side_b": 4
    },
    {
      "a_finalises": true,
      "b_finalises": false,
      "conflicting_finality": false,
      "quorum": 7,
      "side_a": 7,
      "side_b": 3
    },
    {
      "a_finalises": true,
      "b_finalises": false,
      "conflicting_finality": false,
      "quorum": 7,
      "side_a": 8,
      "side_b": 2
    },
    {
      "a_finalises": true,
      "b_finalises": false,
      "conflicting_finality": false,
      "quorum": 7,
      "side_a": 9,
      "side_b": 1
    },
    {
      "a_finalises": true,
      "b_finalises": false,
      "conflicting_finality": false,
      "quorum": 7,
      "side_a": 10,
      "side_b": 0
    }
  ]
}
```

## Limits

- does not model Byzantine equivocation across the split; see T6

## Failures discovered

- none

## Proposed fixes

- finality halts on both sides until a quorum re-forms
- no local-finality fallback is permitted

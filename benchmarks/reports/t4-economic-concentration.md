# T4 — Economic concentration

**Status:** pass

## Attack model

One actor acquires 90%+ of the supply and attempts every governance action a token normally buys.

## Assumptions

- wealth may buy services and storage
- wealth may never buy rule authority

## Results

```json
{
  "attacks_attempted": 5,
  "attacks_succeeded": 0,
  "authority_operations_available": 0,
  "whale_share_of_released": 0.996
}
```

## Evidence

```json
{
  "attack_results": {
    "amend_constitution": false,
    "burn_or_decay_others": false,
    "change_validator_weight": false,
    "priority_in_consensus": false,
    "vote_on_protocol_change": false
  },
  "validator_weight": 1
}
```

## Limits

- market power still lets a whale outbid others for storage and compute

## Failures discovered

- none

## Proposed fixes

- never add a vote opcode
- equal validator weight is constitutional, not a parameter

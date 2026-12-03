# T1 — Node extinction

**Status:** pass

## Attack model

Kill up to 100% of replicas and ask whether the state is still recoverable.

## Assumptions

- 12 replicas hold erasure-coded shards of the state
- reconstruction needs any 5 shards
- shards are independently stored (S-12)

## Results

```json
{
  "correlated_single_domain_case": [
    {
      "alive": 0,
      "killed": 1,
      "note": "all replicas in one domain",
      "recoverable": false
    }
  ],
  "first_unrecoverable_at": {
    "alive": 4,
    "killed": 8,
    "recoverable": false
  },
  "threshold_shards": 5
}
```

## Evidence

```json
{
  "table": [
    {
      "alive": 12,
      "killed": 0,
      "recoverable": true
    },
    {
      "alive": 9,
      "killed": 3,
      "recoverable": true
    },
    {
      "alive": 7,
      "killed": 5,
      "recoverable": true
    },
    {
      "alive": 6,
      "killed": 6,
      "recoverable": true
    },
    {
      "alive": 5,
      "killed": 7,
      "recoverable": true
    },
    {
      "alive": 4,
      "killed": 8,
      "recoverable": false
    },
    {
      "alive": 3,
      "killed": 9,
      "recoverable": false
    },
    {
      "alive": 2,
      "killed": 10,
      "recoverable": false
    },
    {
      "alive": 1,
      "killed": 11,
      "recoverable": false
    },
    {
      "alive": 0,
      "killed": 12,
      "recoverable": false
    }
  ]
}
```

## Limits

- erasure coding protects against random loss, not against an adversary who deletes shards
- the test does not model silent corruption; see T8 + checksum verification

## Failures discovered

- none

## Proposed fixes

- publish k and n in the operator guide
- require MIN_DOMAINS independent storage classes

# ISSUE: nodes sometimes disagree on which equal-length fork is canonical

## Summary

When two nodes mine competing blocks at the **same height** (a natural fork),
the cluster is supposed to converge on one canonical chain deterministically.
We document the rule as "longest chain wins; equal-height ties go to the chain
with the **lexicographically smaller tip hash**", and our TypeScript client SDK
picks the fork that way.

The Python node appears to pick the **other** fork in the tie case. In a mixed
cluster (Python nodes + the TS driver verifying convergence) the two sides can
settle on *different* tips at the same height, so a client that trusts the TS
SDK's view of "the canonical tip" disagrees with what the Python node considers
canonical.

## Observed symptom

- Build two valid chains of equal height whose tips differ.
- The documented/expected winner is the one with the **smaller** tip hash.
- The Python fork-choice instead prefers the chain with the **larger** tip hash.

A single regression test reproduces it:

```
python -m pytest ledger/tests/test_regression_tiebreak.py
```

It fails on `main`. The rest of the Python suite and the entire TypeScript
suite pass, which is what makes this sneaky — general convergence still
"happens" (the network does reach *a* single tip), it just isn't the tip the
documented rule and the TS SDK select.

## Expected

At equal height, `Chain.is_better_than` / `choose_best` must prefer the chain
with the lexicographically **smaller** tip hash, matching `ts/src/sdk.ts`
(`isBetterThan`) and the rule described in `README.md` and `TASK.md`.

## Not in scope

No public-API or wire-format change is expected; the hashing, transaction,
block, state and mempool layers are believed correct.

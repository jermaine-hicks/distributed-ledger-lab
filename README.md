# distributed-ledger-lab

A small but realistic **polyglot distributed ledger**. Two interoperating
components share one JSON wire protocol:

- **Python ledger node** (`ledger/`) — an account-model blockchain node with
  hash-linked blocks, transaction validation, double-spend prevention via
  per-account nonces, a deterministic mempool, block production, chain-reorg /
  fork-choice (longest valid chain), and an in-process network simulator.
- **TypeScript client SDK + cluster simulator** (`ts/`) — typed wire-protocol
  definitions, a transaction/block builder, a TS port of the account-state and
  fork-choice logic, and a multi-node cluster driver that submits transactions
  and asserts convergence.

The two sides agree on hashing through a shared **canonical JSON** encoding
(sorted keys, no whitespace, UTF-8), so a block hashed in Python and the same
block hashed in TypeScript produce identical digests. Sample fixtures generated
by the Python node (`fixtures/sample_chain.json`) are checked by the TS interop
tests.

## Layout

```
ledger/                 Python node
  node/                 hashing, transaction, block, state, chain, mempool, node, network
  tests/                pytest suite
ts/                     TypeScript SDK + cluster
  src/                  wire.ts, sdk.ts, cluster.ts
  test/                 vitest suite
fixtures/               shared JSON fixtures + generator
```

## Running

Python (from repo root):

```
python -m pytest
```

TypeScript (from `ts/`):

```
npm install
npm test          # vitest
npm run build     # tsc type-check + emit
```

Regenerate the shared fixtures (rarely needed):

```
python fixtures/gen_fixtures.py
```

## Domain model

- **Accounts, not UTXOs.** Each account has a balance and a *next expected
  nonce*. A transaction is applicable only if its nonce equals the sender's
  expected nonce and the sender can afford the amount. Replaying a spent nonce
  is rejected — this is the double-spend defense.
- **Hash-linked blocks.** A block's id is the SHA-256 of its header, which folds
  in `prev_hash`, so mutating any ancestor invalidates every descendant.
- **Fork choice.** The canonical chain is the *longest valid chain*; ties at
  equal height are broken deterministically by preferring the lexicographically
  **smaller** tip hash, so every honest node converges without coordination.

See `TASK.md` for the full specification and acceptance criteria, and
`ISSUE.md` for the currently-open bug report.

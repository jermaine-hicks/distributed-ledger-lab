/**
 * Client SDK: constructing transactions and blocks, and a lightweight TS port
 * of the account-state / fork-choice logic so the cluster driver can validate
 * convergence independently of the Python node.
 */

import {
  COINBASE_SENDER,
  ZERO_HASH,
  WireBlock,
  WireTransaction,
  blockHash,
  sha256Hex,
  txId,
  txRoot,
} from "./wire.js";

let nonceMemo = 0;

/** Build a transaction with a stable, content-addressable id. */
export function makeTransaction(
  sender: string,
  recipient: string,
  amount: number,
  nonce: number,
  memo = "",
): WireTransaction {
  if (amount < 0) throw new Error("amount must be non-negative");
  if (nonce < 0) throw new Error("nonce must be non-negative");
  return { sender, recipient, amount, nonce, memo };
}

/** Build a coinbase (block reward) transaction. */
export function makeCoinbase(
  recipient: string,
  height: number,
  amount = 50,
): WireTransaction {
  return makeTransaction(
    COINBASE_SENDER,
    recipient,
    amount,
    0,
    `reward:${height}`,
  );
}

/** Assemble a block, computing its tx_root from the transactions. */
export function makeBlock(
  height: number,
  prevHash: string,
  transactions: WireTransaction[],
  producer: string,
  nonce: number,
): WireBlock {
  const root = txRoot(transactions.map(txId));
  return {
    height,
    prev_hash: prevHash,
    tx_root: root,
    producer,
    nonce,
    transactions,
  };
}

export function genesisBlock(): WireBlock {
  return makeBlock(0, ZERO_HASH, [], "genesis", 0);
}

// ---------------------------------------------------------------------------
// Account state (TS mirror of ledger/node/state.py)
// ---------------------------------------------------------------------------

export class AccountState {
  balances = new Map<string, number>();
  nonces = new Map<string, number>();

  clone(): AccountState {
    const s = new AccountState();
    s.balances = new Map(this.balances);
    s.nonces = new Map(this.nonces);
    return s;
  }

  balanceOf(account: string): number {
    return this.balances.get(account) ?? 0;
  }

  nonceOf(account: string): number {
    return this.nonces.get(account) ?? 0;
  }

  canApply(tx: WireTransaction): boolean {
    if (tx.sender === COINBASE_SENDER) return true;
    if (tx.nonce !== this.nonceOf(tx.sender)) return false;
    if (this.balanceOf(tx.sender) < tx.amount) return false;
    return true;
  }

  applyTx(tx: WireTransaction): void {
    if (!this.canApply(tx)) {
      throw new Error(`cannot apply tx from ${tx.sender} (nonce ${tx.nonce})`);
    }
    if (tx.sender !== COINBASE_SENDER) {
      this.balances.set(tx.sender, this.balanceOf(tx.sender) - tx.amount);
      this.nonces.set(tx.sender, this.nonceOf(tx.sender) + 1);
    }
    this.balances.set(tx.recipient, this.balanceOf(tx.recipient) + tx.amount);
  }

  applyBlock(txs: WireTransaction[]): void {
    const trial = this.clone();
    for (const tx of txs) trial.applyTx(tx);
    this.balances = trial.balances;
    this.nonces = trial.nonces;
  }
}

// ---------------------------------------------------------------------------
// Chain validation + fork choice (TS mirror of ledger/node/chain.py)
// ---------------------------------------------------------------------------

export function validateChain(blocks: WireBlock[]): void {
  if (blocks.length === 0) throw new Error("empty chain");
  const first = blocks[0];
  if (first.height !== 0) throw new Error("first block must be height 0");
  if (first.prev_hash !== ZERO_HASH) throw new Error("bad genesis prev_hash");

  const state = new AccountState();
  let prev: WireBlock | null = null;
  for (const block of blocks) {
    if (prev) {
      if (block.height !== prev.height + 1) {
        throw new Error(`non-contiguous height at ${block.height}`);
      }
      if (block.prev_hash !== blockHash(prev)) {
        throw new Error(`broken hash link at ${block.height}`);
      }
    }
    const recomputed = txRoot(block.transactions.map(txId));
    if (block.tx_root !== recomputed) {
      throw new Error(`tx_root mismatch at ${block.height}`);
    }
    state.applyBlock(block.transactions);
    prev = block;
  }
}

export function isValidChain(blocks: WireBlock[]): boolean {
  try {
    validateChain(blocks);
    return true;
  } catch {
    return false;
  }
}

export function deriveState(blocks: WireBlock[]): AccountState {
  const state = new AccountState();
  for (const block of blocks) state.applyBlock(block.transactions);
  return state;
}

export function tipHash(blocks: WireBlock[]): string {
  return blockHash(blocks[blocks.length - 1]);
}

export function tipHeight(blocks: WireBlock[]): number {
  return blocks[blocks.length - 1].height;
}

/**
 * Fork-choice: is chain `a` better than chain `b`?
 * Longest chain wins; equal height ties break to the lexicographically smaller
 * tip hash. Mirrors `Chain.is_better_than` in Python.
 */
export function isBetterThan(a: WireBlock[], b: WireBlock[]): boolean {
  const ha = tipHeight(a);
  const hb = tipHeight(b);
  if (ha !== hb) return ha > hb;
  return tipHash(a) < tipHash(b);
}

export function chooseBest(chains: WireBlock[][]): WireBlock[] {
  if (chains.length === 0) throw new Error("no chains");
  let best = chains[0];
  for (const c of chains.slice(1)) {
    if (isBetterThan(c, best)) best = c;
  }
  return best;
}

/** A unique short memo for distinguishing otherwise-identical client txs. */
export function uniqueMemo(prefix = "tx"): string {
  nonceMemo += 1;
  return `${prefix}:${sha256Hex(String(nonceMemo)).slice(0, 8)}`;
}

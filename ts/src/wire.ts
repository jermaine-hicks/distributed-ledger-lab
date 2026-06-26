/**
 * Shared wire protocol between the TypeScript SDK and the Python ledger node.
 *
 * Both sides serialize structures through {@link canonicalJson} (sorted keys,
 * no whitespace, UTF-8) before hashing, so a transaction or block hashed in
 * TypeScript yields the same digest as the same structure hashed in Python
 * (`ledger/node/hashing.py`).
 *
 * The types here mirror `Transaction.to_dict()` / `Block.to_dict()` exactly.
 */

import { createHash } from "node:crypto";

export const COINBASE_SENDER = "COINBASE";
export const ZERO_HASH = "0".repeat(64);

/** Wire form of a transaction (mirror of Python `Transaction.to_dict`). */
export interface WireTransaction {
  sender: string;
  recipient: string;
  amount: number;
  nonce: number;
  memo: string;
}

/** Wire form of a block (mirror of Python `Block.to_dict`). */
export interface WireBlock {
  height: number;
  prev_hash: string;
  tx_root: string;
  producer: string;
  nonce: number;
  transactions: WireTransaction[];
}

/** Block header — the subset that is hashed to derive the block id. */
export interface BlockHeader {
  height: number;
  prev_hash: string;
  tx_root: string;
  producer: string;
  nonce: number;
}

/** Wire message kinds exchanged between nodes. */
export type WireMessageType = "announce_block" | "submit_tx" | "request_tip";

export interface AnnounceBlockMessage {
  type: "announce_block";
  sender: string;
  block: WireBlock;
}

export interface SubmitTxMessage {
  type: "submit_tx";
  sender: string;
  tx: WireTransaction;
}

export interface RequestTipMessage {
  type: "request_tip";
  sender: string;
}

export type WireMessage =
  | AnnounceBlockMessage
  | SubmitTxMessage
  | RequestTipMessage;

/**
 * Canonical JSON serialization: object keys sorted recursively, no whitespace.
 * Must stay byte-for-byte compatible with Python's `canonical_json`.
 */
export function canonicalJson(value: unknown): string {
  return JSON.stringify(sortDeep(value));
}

function sortDeep(value: unknown): unknown {
  if (Array.isArray(value)) {
    return value.map(sortDeep);
  }
  if (value !== null && typeof value === "object") {
    const out: Record<string, unknown> = {};
    for (const key of Object.keys(value as Record<string, unknown>).sort()) {
      out[key] = sortDeep((value as Record<string, unknown>)[key]);
    }
    return out;
  }
  return value;
}

/** SHA-256 hex of a string (UTF-8) or any JSON-serializable structure. */
export function sha256Hex(value: unknown): string {
  const payload =
    typeof value === "string" ? value : canonicalJson(value);
  return createHash("sha256").update(payload, "utf8").digest("hex");
}

/** Deterministic root over an ordered list of txids. */
export function txRoot(txids: string[]): string {
  return sha256Hex(txids);
}

/** Content hash / id of a transaction. */
export function txId(tx: WireTransaction): string {
  return sha256Hex({
    sender: tx.sender,
    recipient: tx.recipient,
    amount: tx.amount,
    nonce: tx.nonce,
    memo: tx.memo,
  });
}

/** Hash of a block (over its header). */
export function blockHash(block: WireBlock | BlockHeader): string {
  const header: BlockHeader = {
    height: block.height,
    prev_hash: block.prev_hash,
    tx_root: block.tx_root,
    producer: block.producer,
    nonce: block.nonce,
  };
  return sha256Hex(header);
}

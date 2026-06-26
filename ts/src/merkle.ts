/**
 * Binary Merkle tree over txids, mirroring `ledger/node/merkle.py`.
 *
 * Same construction rules (duplicate the last node on odd levels; parent =
 * sha256(leftHex + rightHex)), so a proof produced by the Python node verifies
 * here and vice versa.
 */

import { sha256Hex } from "./wire.js";

export const EMPTY_ROOT = sha256Hex("");

function hashPair(left: string, right: string): string {
  return sha256Hex(left + right);
}

export function merkleRoot(leaves: string[]): string {
  if (leaves.length === 0) return EMPTY_ROOT;
  let level = [...leaves];
  while (level.length > 1) {
    if (level.length % 2 === 1) level.push(level[level.length - 1]);
    const next: string[] = [];
    for (let i = 0; i < level.length; i += 2) {
      next.push(hashPair(level[i], level[i + 1]));
    }
    level = next;
  }
  return level[0];
}

export interface ProofStep {
  sibling: string;
  /** True if the sibling is on the right of our running hash. */
  sibling_is_right: boolean;
}

export function merkleProof(leaves: string[], index: number): ProofStep[] {
  if (index < 0 || index >= leaves.length) {
    throw new RangeError("leaf index out of range");
  }
  const proof: ProofStep[] = [];
  let level = [...leaves];
  let idx = index;
  while (level.length > 1) {
    if (level.length % 2 === 1) level.push(level[level.length - 1]);
    if (idx % 2 === 0) {
      proof.push({ sibling: level[idx + 1], sibling_is_right: true });
    } else {
      proof.push({ sibling: level[idx - 1], sibling_is_right: false });
    }
    const next: string[] = [];
    for (let i = 0; i < level.length; i += 2) {
      next.push(hashPair(level[i], level[i + 1]));
    }
    level = next;
    idx = Math.floor(idx / 2);
  }
  return proof;
}

export function verifyProof(
  leaf: string,
  proof: ProofStep[],
  root: string,
): boolean {
  let running = leaf;
  for (const step of proof) {
    running = step.sibling_is_right
      ? hashPair(running, step.sibling)
      : hashPair(step.sibling, running);
  }
  return running === root;
}

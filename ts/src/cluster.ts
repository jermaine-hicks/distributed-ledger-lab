/**
 * Multi-node cluster simulator / driver.
 *
 * Each {@link ClusterNode} maintains its own canonical chain plus a pool of
 * known blocks, and reorgs onto the best valid chain it can assemble whenever a
 * new block arrives. The {@link Cluster} wires nodes together, queues block
 * announcements, and lets a test drive deterministic delivery and assert
 * convergence — the TS analogue of the Python `Network`.
 */

import {
  WireBlock,
  WireTransaction,
  blockHash,
} from "./wire.js";
import {
  AccountState,
  chooseBest,
  deriveState,
  genesisBlock,
  isValidChain,
  makeBlock,
  makeCoinbase,
  tipHash,
} from "./sdk.js";

export const BLOCK_REWARD = 50;

export class ClusterNode {
  readonly id: string;
  chain: WireBlock[];
  knownBlocks = new Map<string, WireBlock>();
  mempool: WireTransaction[] = [];

  constructor(id: string) {
    this.id = id;
    const g = genesisBlock();
    this.chain = [g];
    this.knownBlocks.set(blockHash(g), g);
  }

  get height(): number {
    return this.chain[this.chain.length - 1].height;
  }

  get tip(): WireBlock {
    return this.chain[this.chain.length - 1];
  }

  get tipHash(): string {
    return tipHash(this.chain);
  }

  state(): AccountState {
    return deriveState(this.chain);
  }

  balanceOf(account: string): number {
    return this.state().balanceOf(account);
  }

  submit(tx: WireTransaction): void {
    this.mempool.push(tx);
  }

  /** Select an applicable, deterministically ordered batch from the mempool. */
  private selectTxs(limit = 100): WireTransaction[] {
    const trial = this.state().clone();
    const ordered = [...this.mempool].sort((a, b) => {
      if (a.sender !== b.sender) return a.sender < b.sender ? -1 : 1;
      if (a.nonce !== b.nonce) return a.nonce - b.nonce;
      return a.memo < b.memo ? -1 : a.memo > b.memo ? 1 : 0;
    });
    const selected: WireTransaction[] = [];
    let progress = true;
    while (progress && selected.length < limit) {
      progress = false;
      for (const tx of ordered) {
        if (selected.includes(tx)) continue;
        if (selected.length >= limit) break;
        if (trial.canApply(tx)) {
          trial.applyTx(tx);
          selected.push(tx);
          progress = true;
        }
      }
    }
    return selected;
  }

  produceBlock(coinbaseTo?: string): WireBlock {
    const selected = this.selectTxs();
    const coinbase = makeCoinbase(coinbaseTo ?? this.id, this.height + 1, BLOCK_REWARD);
    const txs = [coinbase, ...selected];
    const block = makeBlock(
      this.height + 1,
      this.tipHash,
      txs,
      this.id,
      this.height + 1,
    );
    this.chain.push(block);
    this.knownBlocks.set(blockHash(block), block);
    // drop confirmed
    const confirmed = new Set(selected);
    this.mempool = this.mempool.filter((t) => !confirmed.has(t));
    return block;
  }

  receiveBlock(block: WireBlock): boolean {
    const h = blockHash(block);
    if (this.knownBlocks.has(h)) return false;
    this.knownBlocks.set(h, block);
    return this.reconsider();
  }

  private reconsider(): boolean {
    const candidates = this.assembleChains();
    if (candidates.length === 0) return false;
    const best = chooseBest(candidates);
    if (tipHash(best) !== this.tipHash) {
      this.chain = best;
      return true;
    }
    return false;
  }

  private assembleChains(): WireBlock[][] {
    const byHash = this.knownBlocks;
    const childCount = new Map<string, number>();
    for (const blk of byHash.values()) {
      childCount.set(blk.prev_hash, (childCount.get(blk.prev_hash) ?? 0) + 1);
    }
    const tips: string[] = [];
    for (const h of byHash.keys()) {
      if (!childCount.has(h)) tips.push(h);
    }

    const chains: WireBlock[][] = [];
    for (const tip of tips) {
      const seq: WireBlock[] = [];
      let cursor: string | null = tip;
      while (cursor !== null && byHash.has(cursor)) {
        const blk: WireBlock = byHash.get(cursor)!;
        seq.push(blk);
        cursor = blk.height === 0 ? null : blk.prev_hash;
      }
      seq.reverse();
      if (seq.length > 0 && seq[0].height === 0 && isValidChain(seq)) {
        chains.push(seq);
      }
    }
    return chains;
  }
}

export interface Announcement {
  from: string;
  to: string;
  block: WireBlock;
}

export class Cluster {
  nodes = new Map<string, ClusterNode>();
  queue: Announcement[] = [];
  delivered = 0;

  addNode(node: ClusterNode): void {
    this.nodes.set(node.id, node);
  }

  peersOf(id: string): string[] {
    return [...this.nodes.keys()].filter((n) => n !== id);
  }

  broadcast(from: string, block: WireBlock): void {
    for (const to of this.peersOf(from)) {
      this.queue.push({ from, to, block });
    }
  }

  deliverNext(): boolean {
    const msg = this.queue.shift();
    if (!msg) return false;
    this.delivered += 1;
    const node = this.nodes.get(msg.to)!;
    const changed = node.receiveBlock(msg.block);
    if (changed) this.broadcast(node.id, node.tip);
    return true;
  }

  deliverAll(maxSteps = 10000): void {
    let steps = 0;
    while (this.queue.length > 0 && steps < maxSteps) {
      this.deliverNext();
      steps += 1;
    }
  }

  converged(): boolean {
    const tips = new Set([...this.nodes.values()].map((n) => n.tipHash));
    return tips.size === 1;
  }

  tips(): Record<string, string> {
    const out: Record<string, string> = {};
    for (const [id, node] of this.nodes) out[id] = node.tipHash;
    return out;
  }
}

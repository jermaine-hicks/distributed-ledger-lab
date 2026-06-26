/**
 * Scenario-driven cluster harness (TS analogue of `ledger/node/simulation.py`).
 *
 * Lets tests script mine / submit / partition / heal / deliver sequences over a
 * {@link Cluster} and assert on convergence and balances, with deterministic
 * results.
 */

import { Cluster, ClusterNode } from "./cluster.js";
import { makeTransaction } from "./sdk.js";
import { Announcement } from "./cluster.js";

export type Step =
  | { op: "mine"; node: string; count?: number }
  | {
      op: "submit";
      node: string;
      sender: string;
      recipient: string;
      amount: number;
      nonce: number;
      memo?: string;
    }
  | { op: "partition"; nodes: string[] }
  | { op: "heal" }
  | { op: "deliver" }
  | { op: "gossip"; node: string };

export class Scenario {
  cluster = new Cluster();
  private partitioned = new Set<string>();

  constructor(nodeIds: string[]) {
    for (const id of nodeIds) this.cluster.addNode(new ClusterNode(id));
  }

  node(id: string): ClusterNode {
    const n = this.cluster.nodes.get(id);
    if (!n) throw new Error(`unknown node ${id}`);
    return n;
  }

  private deliverable(msg: Announcement): boolean {
    return !this.partitioned.has(msg.to) && !this.partitioned.has(msg.from);
  }

  private drain(maxSteps = 100000): void {
    let steps = 0;
    const held: Announcement[] = [];
    while (this.cluster.queue.length > 0 && steps < maxSteps) {
      const msg = this.cluster.queue.shift()!;
      steps += 1;
      if (!this.deliverable(msg)) {
        held.push(msg);
        continue;
      }
      this.cluster.delivered += 1;
      const node = this.cluster.nodes.get(msg.to)!;
      if (node.receiveBlock(msg.block)) {
        this.cluster.broadcast(node.id, node.tip);
      }
    }
    for (const m of held) this.cluster.queue.push(m);
  }

  run(steps: Step[]): void {
    for (const step of steps) this.exec(step);
  }

  private exec(step: Step): void {
    switch (step.op) {
      case "mine": {
        const node = this.node(step.node);
        const count = step.count ?? 1;
        for (let i = 0; i < count; i++) {
          const block = node.produceBlock();
          this.cluster.broadcast(step.node, block);
        }
        break;
      }
      case "submit":
        this.node(step.node).submit(
          makeTransaction(
            step.sender,
            step.recipient,
            step.amount,
            step.nonce,
            step.memo ?? "",
          ),
        );
        break;
      case "partition":
        for (const id of step.nodes) this.partitioned.add(id);
        break;
      case "heal": {
        const healed = [...this.partitioned];
        this.partitioned.clear();
        for (const id of healed) {
          this.cluster.broadcast(id, this.node(id).tip);
        }
        break;
      }
      case "deliver":
        this.drain();
        break;
      case "gossip":
        this.cluster.broadcast(step.node, this.node(step.node).tip);
        break;
    }
  }

  converged(): boolean {
    return this.cluster.converged();
  }

  heights(): Record<string, number> {
    const out: Record<string, number> = {};
    for (const [id, n] of this.cluster.nodes) out[id] = n.height;
    return out;
  }

  balances(nodeId: string): Record<string, number> {
    const state = this.node(nodeId).state();
    return Object.fromEntries(state.balances);
  }
}

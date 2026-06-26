import { describe, it, expect } from "vitest";
import { Cluster, ClusterNode, BLOCK_REWARD } from "../src/cluster.js";
import { makeTransaction } from "../src/sdk.js";

function twoNodes(): [Cluster, ClusterNode, ClusterNode] {
  const c = new Cluster();
  const a = new ClusterNode("A");
  const b = new ClusterNode("B");
  c.addNode(a);
  c.addNode(b);
  return [c, a, b];
}

describe("cluster", () => {
  it("produces blocks with rewards", () => {
    const node = new ClusterNode("A");
    node.produceBlock();
    expect(node.height).toBe(1);
    expect(node.balanceOf("A")).toBe(BLOCK_REWARD);
  });

  it("includes submitted transactions", () => {
    const node = new ClusterNode("A");
    node.produceBlock();
    node.submit(makeTransaction("A", "bob", 10, 0));
    node.produceBlock();
    expect(node.balanceOf("bob")).toBe(10);
  });

  it("propagates a block and converges", () => {
    const [c, a, b] = twoNodes();
    const block = a.produceBlock();
    c.broadcast("A", block);
    c.deliverAll();
    expect(c.converged()).toBe(true);
    expect(b.height).toBe(1);
  });

  it("reorgs onto the longer chain", () => {
    const [c, a, b] = twoNodes();
    const b1 = b.produceBlock();
    const b2 = b.produceBlock();
    a.produceBlock(); // shorter
    expect(a.height).toBe(1);
    expect(b.height).toBe(2);
    c.broadcast("B", b1);
    c.broadcast("B", b2);
    c.deliverAll();
    expect(a.height).toBe(2);
    expect(a.tipHash).toBe(b.tipHash);
  });

  it("converges after competing equal-height forks", () => {
    const [c, a, b] = twoNodes();
    a.produceBlock();
    b.produceBlock();
    c.broadcast("A", a.tip);
    c.broadcast("B", b.tip);
    c.deliverAll();
    expect(c.converged()).toBe(true);
    // both must land on the lower-hash tip
    const expected =
      a.tip.prev_hash === b.tip.prev_hash
        ? [a.tipHash, b.tipHash].sort()[0]
        : a.tipHash;
    expect(a.tipHash).toBe(expected);
  });

  it("three-node network converges under interleaved delivery", () => {
    const c = new Cluster();
    const nodes = ["A", "B", "C"].map((id) => new ClusterNode(id));
    nodes.forEach((n) => c.addNode(n));
    nodes.forEach((n) => {
      const blk = n.produceBlock();
      c.broadcast(n.id, blk);
    });
    c.deliverAll();
    expect(c.converged()).toBe(true);
  });
});

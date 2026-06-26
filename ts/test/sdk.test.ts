import { describe, it, expect } from "vitest";
import {
  AccountState,
  makeTransaction,
  makeCoinbase,
  makeBlock,
  genesisBlock,
  validateChain,
  isValidChain,
  isBetterThan,
  chooseBest,
  deriveState,
} from "../src/sdk.js";
import { blockHash, WireBlock } from "../src/wire.js";

function build(parent: WireBlock, txs = [] as any[], producer = "p", nonce?: number) {
  const h = parent.height + 1;
  return makeBlock(h, blockHash(parent), txs, producer, nonce ?? h);
}

describe("account state", () => {
  it("applies coinbase and transfer", () => {
    const s = new AccountState();
    s.applyTx(makeCoinbase("alice", 1));
    s.applyTx(makeTransaction("alice", "bob", 30, 0));
    expect(s.balanceOf("alice")).toBe(20);
    expect(s.balanceOf("bob")).toBe(30);
    expect(s.nonceOf("alice")).toBe(1);
  });

  it("rejects double-spend on the same nonce", () => {
    const s = new AccountState();
    s.applyTx(makeCoinbase("alice", 1, 100));
    s.applyTx(makeTransaction("alice", "bob", 60, 0));
    expect(() => s.applyTx(makeTransaction("alice", "carol", 60, 0))).toThrow();
  });

  it("block application is atomic", () => {
    const s = new AccountState();
    s.applyTx(makeCoinbase("alice", 1, 50));
    expect(() =>
      s.applyBlock([
        makeTransaction("alice", "bob", 20, 0),
        makeTransaction("alice", "carol", 999, 1),
      ]),
    ).toThrow();
    expect(s.balanceOf("alice")).toBe(50);
  });
});

describe("chain validation", () => {
  it("accepts a valid chain", () => {
    const g = genesisBlock();
    const b1 = build(g, [makeCoinbase("alice", 1)], "A");
    const b2 = build(b1, [makeTransaction("alice", "bob", 20, 0)], "A");
    expect(isValidChain([g, b1, b2])).toBe(true);
    expect(deriveState([g, b1, b2]).balanceOf("bob")).toBe(20);
  });

  it("rejects a broken hash link", () => {
    const g = genesisBlock();
    const b1 = build(g, [makeCoinbase("alice", 1)], "A");
    const forged = makeBlock(2, "00".repeat(32), [], "X", 2);
    expect(() => validateChain([g, b1, forged])).toThrow();
  });

  it("rejects an overspend", () => {
    const g = genesisBlock();
    const b1 = build(g, [makeCoinbase("alice", 1, 10)], "A");
    const b2 = build(b1, [makeTransaction("alice", "bob", 999, 0)], "A");
    expect(() => validateChain([g, b1, b2])).toThrow();
  });
});

describe("fork choice", () => {
  it("prefers the longer chain", () => {
    const g = genesisBlock();
    const a1 = build(g, [makeCoinbase("a", 1)], "A");
    const a2 = build(a1, [makeCoinbase("a", 2)], "A");
    const short = [g, a1];
    const long = [g, a1, a2];
    expect(isBetterThan(long, short)).toBe(true);
    expect(isBetterThan(short, long)).toBe(false);
  });

  it("breaks equal-height ties toward the lower tip hash", () => {
    const g = genesisBlock();
    const a1 = build(g, [makeCoinbase("a", 1)], "A", 1);
    const b1 = build(g, [makeCoinbase("b", 1)], "B", 99);
    const ca = [g, a1];
    const cb = [g, b1];
    const [lo, hi] =
      blockHash(a1) < blockHash(b1) ? [ca, cb] : [cb, ca];
    expect(isBetterThan(lo, hi)).toBe(true);
    expect(isBetterThan(hi, lo)).toBe(false);
    expect(chooseBest([ca, cb])).toBe(lo);
    expect(chooseBest([cb, ca])).toBe(lo);
  });
});

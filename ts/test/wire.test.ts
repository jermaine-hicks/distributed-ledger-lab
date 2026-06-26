import { describe, it, expect } from "vitest";
import {
  canonicalJson,
  sha256Hex,
  txId,
  blockHash,
  ZERO_HASH,
} from "../src/wire.js";

describe("canonical json", () => {
  it("sorts keys", () => {
    expect(canonicalJson({ b: 1, a: 2 })).toBe('{"a":2,"b":1}');
  });

  it("has no whitespace", () => {
    expect(canonicalJson({ x: [1, 2, 3] })).toBe('{"x":[1,2,3]}');
  });

  it("sorts keys recursively", () => {
    expect(canonicalJson({ z: { d: 1, c: 2 }, a: 0 })).toBe(
      '{"a":0,"z":{"c":2,"d":1}}',
    );
  });
});

describe("sha256", () => {
  it("matches the known vector for 'abc'", () => {
    expect(sha256Hex("abc")).toBe(
      "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    );
  });

  it("is order independent over object keys", () => {
    expect(sha256Hex({ a: 1, b: 2 })).toBe(sha256Hex({ b: 2, a: 1 }));
  });
});

describe("ids", () => {
  it("txId is deterministic", () => {
    const tx = { sender: "a", recipient: "b", amount: 1, nonce: 0, memo: "" };
    expect(txId(tx)).toBe(txId({ ...tx }));
  });

  it("zero hash is 64 zeros", () => {
    expect(ZERO_HASH).toBe("0".repeat(64));
  });

  it("blockHash depends on prev_hash", () => {
    const base = {
      height: 1,
      prev_hash: "aa".repeat(32),
      tx_root: "00".repeat(32),
      producer: "p",
      nonce: 1,
      transactions: [],
    };
    expect(blockHash(base)).not.toBe(
      blockHash({ ...base, prev_hash: "bb".repeat(32) }),
    );
  });
});

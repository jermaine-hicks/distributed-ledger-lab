import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import {
  EMPTY_ROOT,
  merkleRoot,
  merkleProof,
  verifyProof,
  ProofStep,
} from "../src/merkle.js";
import { sha256Hex } from "../src/wire.js";

function leaves(n: number): string[] {
  return Array.from({ length: n }, (_, i) => sha256Hex(`leaf-${i}`));
}

describe("merkle tree", () => {
  it("empty root", () => {
    expect(merkleRoot([])).toBe(EMPTY_ROOT);
  });

  it("single leaf is its own root", () => {
    const l = sha256Hex("only");
    expect(merkleRoot([l])).toBe(l);
  });

  it("order matters", () => {
    const ls = leaves(4);
    expect(merkleRoot(ls)).not.toBe(merkleRoot([...ls].reverse()));
  });

  it.each([1, 2, 3, 4, 5, 8, 9, 16, 17])(
    "proof round-trips for every leaf (n=%i)",
    (n) => {
      const ls = leaves(n);
      const root = merkleRoot(ls);
      for (let i = 0; i < n; i++) {
        expect(verifyProof(ls[i], merkleProof(ls, i), root)).toBe(true);
      }
    },
  );

  it("wrong leaf fails", () => {
    const ls = leaves(8);
    const root = merkleRoot(ls);
    const proof = merkleProof(ls, 3);
    expect(verifyProof(ls[4], proof, root)).toBe(false);
  });

  it("out of range throws", () => {
    expect(() => merkleProof(leaves(3), 9)).toThrow();
  });
});

const here = dirname(fileURLToPath(import.meta.url));
const fixture = JSON.parse(
  readFileSync(join(here, "..", "..", "fixtures", "sample_chain.json"), "utf8"),
) as {
  merkle: {
    leaves: string[];
    root: string;
    proof_index: number;
    proof: ProofStep[];
  };
};

describe("merkle interop with python fixtures", () => {
  it("computes the same root as python", () => {
    expect(merkleRoot(fixture.merkle.leaves)).toBe(fixture.merkle.root);
  });

  it("verifies a python-produced proof", () => {
    const { leaves: ls, root, proof, proof_index } = fixture.merkle;
    expect(verifyProof(ls[proof_index], proof, root)).toBe(true);
  });

  it("produces a proof python would accept (same steps)", () => {
    const { leaves: ls, proof, proof_index } = fixture.merkle;
    const mine = merkleProof(ls, proof_index);
    expect(mine).toEqual(proof);
  });
});

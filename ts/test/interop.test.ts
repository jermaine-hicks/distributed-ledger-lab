/**
 * Interop tests: the TS hashing/validation must agree with the fixtures that
 * were produced by the Python node (`fixtures/sample_chain.json`).
 */
import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { blockHash, txId, WireBlock, WireTransaction } from "../src/wire.js";
import { validateChain, deriveState, tipHash } from "../src/sdk.js";

const here = dirname(fileURLToPath(import.meta.url));
const fixturePath = join(here, "..", "..", "fixtures", "sample_chain.json");
const fixture = JSON.parse(readFileSync(fixturePath, "utf8")) as {
  genesis: { block: WireBlock; hash: string };
  sample_transaction: { tx: WireTransaction; txid: string };
  chain: { blocks: WireBlock[]; tip_hash: string; balances: Record<string, number> };
};

describe("interop with python fixtures", () => {
  it("genesis hash matches python", () => {
    expect(blockHash(fixture.genesis.block)).toBe(fixture.genesis.hash);
  });

  it("sample transaction id matches python", () => {
    expect(txId(fixture.sample_transaction.tx)).toBe(
      fixture.sample_transaction.txid,
    );
  });

  it("every block hash links correctly", () => {
    const blocks = fixture.chain.blocks;
    for (let i = 1; i < blocks.length; i++) {
      expect(blocks[i].prev_hash).toBe(blockHash(blocks[i - 1]));
    }
  });

  it("the python chain validates under the TS validator", () => {
    expect(() => validateChain(fixture.chain.blocks)).not.toThrow();
  });

  it("tip hash matches python", () => {
    expect(tipHash(fixture.chain.blocks)).toBe(fixture.chain.tip_hash);
  });

  it("derived balances match python", () => {
    const state = deriveState(fixture.chain.blocks);
    for (const [acct, bal] of Object.entries(fixture.chain.balances)) {
      expect(state.balanceOf(acct)).toBe(bal);
    }
  });
});

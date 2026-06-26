import { describe, it, expect } from "vitest";
import { Scenario } from "../src/scenario.js";

describe("scenario harness", () => {
  it("mines and converges", () => {
    const sim = new Scenario(["A", "B", "C"]);
    sim.run([
      { op: "mine", node: "A" },
      { op: "deliver" },
    ]);
    expect(sim.converged()).toBe(true);
    expect(sim.heights().B).toBe(1);
  });

  it("longest chain wins after a race", () => {
    const sim = new Scenario(["A", "B"]);
    sim.run([
      { op: "mine", node: "B", count: 2 },
      { op: "mine", node: "A", count: 1 },
      { op: "deliver" },
    ]);
    expect(sim.converged()).toBe(true);
    expect(sim.heights().A).toBe(2);
  });

  it("partition then heal converges", () => {
    const sim = new Scenario(["A", "B", "C"]);
    sim.run([
      { op: "partition", nodes: ["C"] },
      { op: "mine", node: "A", count: 2 },
      { op: "deliver" },
      { op: "heal" },
      { op: "deliver" },
    ]);
    expect(sim.converged()).toBe(true);
    expect(sim.heights().C).toBe(2);
  });

  it("transactions flow through", () => {
    const sim = new Scenario(["A", "B"]);
    sim.run([
      { op: "mine", node: "A" },
      { op: "submit", node: "A", sender: "A", recipient: "bob", amount: 30, nonce: 0 },
      { op: "mine", node: "A" },
      { op: "deliver" },
    ]);
    expect(sim.converged()).toBe(true);
    expect(sim.balances("B").bob).toBe(30);
    expect(sim.balances("B").A).toBe(70);
  });

  it("competing equal-height forks resolve deterministically", () => {
    const sim = new Scenario(["A", "B"]);
    sim.run([
      { op: "mine", node: "A" },
      { op: "mine", node: "B" },
      { op: "gossip", node: "A" },
      { op: "gossip", node: "B" },
      { op: "deliver" },
    ]);
    expect(sim.converged()).toBe(true);
  });
});

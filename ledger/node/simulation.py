"""Scenario-driven multi-node simulation harness.

This sits on top of :class:`Node` and :class:`Network` and provides a small
declarative scenario format so tests (and humans) can script complex
mine/partition/heal sequences and then assert on the resulting state without
hand-wiring deliveries each time.

A scenario is a list of steps; each step is a tuple ``(op, *args)``:

  * ``("mine", node_id[, n])``        — node mines ``n`` blocks (default 1) and
                                        broadcasts each new tip.
  * ``("submit", node_id, sender, recipient, amount, nonce[, memo])``
                                        — push a transaction into a node's pool.
  * ``("partition", [node_ids...])``  — start dropping messages to these nodes.
  * ``("heal",)``                     — clear all partitions.
  * ``("deliver",)``                  — drain all currently deliverable messages.
  * ``("gossip", node_id)``           — re-announce a node's current tip.

The harness is deterministic, so a given scenario always yields the same final
tips/balances.
"""

from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

from .network import Network, Message
from .node import Node
from .transaction import Transaction


class SimulationError(Exception):
    pass


class Simulation:
    def __init__(self, node_ids: Sequence[str]) -> None:
        self.network = Network()
        for nid in node_ids:
            self.network.add_node(Node(nid))
        self._partitioned: set[str] = set()

    # ------------------------------------------------------------------ #
    @property
    def nodes(self) -> Dict[str, Node]:
        return self.network.nodes

    def node(self, node_id: str) -> Node:
        if node_id not in self.network.nodes:
            raise SimulationError(f"unknown node {node_id}")
        return self.network.nodes[node_id]

    # ------------------------------------------------------------------ #
    # Partition-aware delivery
    # ------------------------------------------------------------------ #
    def _deliverable(self, msg: Message) -> bool:
        """Drop messages to/from a partitioned node."""
        if msg.recipient in self._partitioned:
            return False
        if msg.sender in self._partitioned:
            return False
        return True

    def _drain(self, max_steps: int = 100_000) -> None:
        steps = 0
        held: List[Message] = []
        while self.network.queue and steps < max_steps:
            msg = self.network.queue.popleft()
            steps += 1
            if not self._deliverable(msg):
                held.append(msg)
                continue
            self.network.delivered += 1
            node = self.network.nodes[msg.recipient]
            if node.receive_block(msg.block):
                self.network.broadcast(node.node_id, node.chain.tip)
        # re-queue messages held back by the partition for later delivery
        for m in held:
            self.network.queue.append(m)

    # ------------------------------------------------------------------ #
    # Step execution
    # ------------------------------------------------------------------ #
    def run(self, steps: Sequence[Tuple]) -> None:
        for step in steps:
            self._exec(step)

    def _exec(self, step: Tuple) -> None:
        op = step[0]
        if op == "mine":
            node_id = step[1]
            count = step[2] if len(step) > 2 else 1
            node = self.node(node_id)
            for _ in range(count):
                block = node.produce_block()
                if block is not None:
                    self.network.broadcast(node_id, block)
        elif op == "submit":
            _, node_id, sender, recipient, amount, nonce, *rest = step
            memo = rest[0] if rest else ""
            self.node(node_id).submit(
                Transaction(sender, recipient, amount, nonce, memo)
            )
        elif op == "partition":
            for nid in step[1]:
                self._partitioned.add(nid)
        elif op == "heal":
            held = list(self._partitioned)
            self._partitioned.clear()
            # after healing, re-gossip the healed nodes' tips so they catch up
            for nid in held:
                self.network.broadcast(nid, self.node(nid).chain.tip)
        elif op == "deliver":
            self._drain()
        elif op == "gossip":
            node = self.node(step[1])
            self.network.broadcast(node.node_id, node.chain.tip)
        else:
            raise SimulationError(f"unknown op {op!r}")

    # ------------------------------------------------------------------ #
    # Assertions / introspection
    # ------------------------------------------------------------------ #
    def converged(self) -> bool:
        return self.network.converged()

    def tips(self) -> Dict[str, str]:
        return self.network.tips()

    def heights(self) -> Dict[str, int]:
        return {nid: n.chain.height for nid, n in self.network.nodes.items()}

    def balances(self, node_id: str) -> Dict[str, int]:
        return dict(self.node(node_id).chain.derive_state().balances)

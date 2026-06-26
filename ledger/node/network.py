"""In-process network simulator.

The :class:`Network` wires a set of :class:`Node` instances together and
delivers block announcements between them. It is deterministic and synchronous:
delivery order is controlled by the caller, which makes it possible to
construct precise reorg scenarios (e.g. "deliver node A's fork to everyone, then
node B's longer fork") in tests.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, List

from .block import Block
from .node import Node


@dataclass
class Message:
    """A block announcement from one node to another."""

    sender: str
    recipient: str
    block: Block


class Network:
    def __init__(self) -> None:
        self.nodes: Dict[str, Node] = {}
        self.queue: Deque[Message] = deque()
        self.delivered: int = 0

    def add_node(self, node: Node) -> None:
        self.nodes[node.node_id] = node

    def peers_of(self, node_id: str) -> List[str]:
        return [nid for nid in self.nodes if nid != node_id]

    def broadcast(self, sender_id: str, block: Block) -> None:
        """Queue a block announcement from ``sender_id`` to all its peers."""
        for peer in self.peers_of(sender_id):
            self.queue.append(Message(sender_id, peer, block))

    def deliver_next(self) -> bool:
        """Deliver a single queued message. Returns ``False`` if queue empty.

        If the delivery causes the recipient to reorg/extend, the recipient
        re-broadcasts its new tip so the change can propagate.
        """
        if not self.queue:
            return False
        msg = self.queue.popleft()
        self.delivered += 1
        node = self.nodes[msg.recipient]
        changed = node.receive_block(msg.block)
        if changed:
            self.broadcast(node.node_id, node.chain.tip)
        return True

    def deliver_all(self, max_steps: int = 10_000) -> None:
        """Drain the queue until the network is quiescent."""
        steps = 0
        while self.queue and steps < max_steps:
            self.deliver_next()
            steps += 1

    def converged(self) -> bool:
        """True when every node shares the same tip hash."""
        tips = {n.chain.tip_hash for n in self.nodes.values()}
        return len(tips) == 1

    def tips(self) -> Dict[str, str]:
        return {nid: n.chain.tip_hash for nid, n in self.nodes.items()}

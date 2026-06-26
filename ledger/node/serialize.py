"""Chain (de)serialization for persistence and wire transfer.

A chain can be dumped to a plain JSON-serializable structure and rebuilt later.
Round-tripping a chain must preserve every block hash exactly (otherwise the
hash links would break), which is what the tests assert. This is also the
format a node would use to bootstrap a peer that asks for the full chain.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

from .block import Block
from .chain import Chain


def chain_to_dict(chain: Chain) -> Dict[str, Any]:
    return {
        "version": 1,
        "height": chain.height,
        "tip": chain.tip_hash,
        "blocks": [b.to_dict() for b in chain.blocks],
    }


def chain_from_dict(data: Dict[str, Any]) -> Chain:
    if data.get("version") != 1:
        raise ValueError(f"unsupported chain version: {data.get('version')}")
    blocks: List[Block] = [Block.from_dict(b) for b in data["blocks"]]
    chain = Chain(blocks)
    # Sanity: the declared tip must match the reconstructed tip.
    if "tip" in data and data["tip"] != chain.tip_hash:
        raise ValueError("declared tip does not match reconstructed chain")
    return chain


def chain_to_json(chain: Chain, *, indent: int | None = None) -> str:
    return json.dumps(chain_to_dict(chain), sort_keys=True, indent=indent)


def chain_from_json(text: str) -> Chain:
    return chain_from_dict(json.loads(text))


def save_chain(chain: Chain, path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(chain_to_json(chain, indent=2))


def load_chain(path: str) -> Chain:
    with open(path, "r", encoding="utf-8") as fh:
        return chain_from_json(fh.read())

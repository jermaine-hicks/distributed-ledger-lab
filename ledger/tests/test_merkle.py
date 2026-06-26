import pytest

from node.hashing import sha256_hex
from node.merkle import (
    EMPTY_ROOT,
    merkle_root,
    merkle_proof,
    verify_proof,
    ProofStep,
)


def _leaves(n):
    return [sha256_hex(f"leaf-{i}") for i in range(n)]


def test_empty_root():
    assert merkle_root([]) == EMPTY_ROOT


def test_single_leaf_root_is_leaf():
    leaf = sha256_hex("only")
    assert merkle_root([leaf]) == leaf


def test_root_is_deterministic():
    leaves = _leaves(5)
    assert merkle_root(leaves) == merkle_root(list(leaves))


def test_root_changes_with_order():
    leaves = _leaves(4)
    assert merkle_root(leaves) != merkle_root(list(reversed(leaves)))


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 8, 9, 16, 17])
def test_proof_round_trip_for_every_leaf(n):
    leaves = _leaves(n)
    root = merkle_root(leaves)
    for i in range(n):
        proof = merkle_proof(leaves, i)
        assert verify_proof(leaves[i], proof, root)


def test_proof_fails_for_wrong_leaf():
    leaves = _leaves(8)
    root = merkle_root(leaves)
    proof = merkle_proof(leaves, 3)
    # verifying a different leaf against the same proof must fail
    assert not verify_proof(leaves[4], proof, root)


def test_proof_fails_for_tampered_root():
    leaves = _leaves(6)
    proof = merkle_proof(leaves, 2)
    assert not verify_proof(leaves[2], proof, "ff" * 32)


def test_proof_index_out_of_range():
    leaves = _leaves(3)
    with pytest.raises(IndexError):
        merkle_proof(leaves, 5)


def test_proof_step_round_trip_dict():
    step = ProofStep(sibling="ab" * 32, sibling_is_right=True)
    assert ProofStep.from_dict(step.to_dict()) == step

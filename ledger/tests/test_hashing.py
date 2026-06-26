from node.hashing import canonical_json, sha256_hex, ZERO_HASH


def test_canonical_json_sorts_keys():
    a = canonical_json({"b": 1, "a": 2})
    b = canonical_json({"a": 2, "b": 1})
    assert a == b == '{"a":2,"b":1}'


def test_canonical_json_no_whitespace():
    assert canonical_json({"x": [1, 2, 3]}) == '{"x":[1,2,3]}'


def test_sha256_hex_is_stable_and_64_chars():
    h1 = sha256_hex({"a": 1, "b": 2})
    h2 = sha256_hex({"b": 2, "a": 1})
    assert h1 == h2
    assert len(h1) == 64
    assert all(c in "0123456789abcdef" for c in h1)


def test_sha256_hex_known_vector():
    # SHA-256 of the literal string "abc"
    assert (
        sha256_hex("abc")
        == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )


def test_zero_hash_is_64_zeros():
    assert ZERO_HASH == "0" * 64

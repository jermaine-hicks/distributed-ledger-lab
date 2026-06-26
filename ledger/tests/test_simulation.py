from node.simulation import Simulation


def test_simple_mine_and_converge():
    sim = Simulation(["A", "B", "C"])
    sim.run([
        ("mine", "A"),
        ("deliver",),
    ])
    assert sim.converged()
    assert sim.heights()["B"] == 1


def test_longest_chain_wins_after_race():
    sim = Simulation(["A", "B"])
    # B mines two blocks while A mines one; after delivery everyone is at B.
    sim.run([
        ("mine", "B", 2),
        ("mine", "A", 1),
        ("deliver",),
    ])
    assert sim.converged()
    assert sim.heights()["A"] == 2
    assert sim.heights()["B"] == 2


def test_partition_then_heal_converges():
    sim = Simulation(["A", "B", "C"])
    sim.run([
        ("partition", ["C"]),
        ("mine", "A", 2),
        ("deliver",),          # C is isolated, A and B sync to height 2
        ("heal",),
        ("deliver",),          # C catches up
    ])
    assert sim.converged()
    assert sim.heights()["C"] == 2


def test_transactions_flow_through_simulation():
    sim = Simulation(["A", "B"])
    sim.run([
        ("mine", "A"),                       # A earns 50
        ("submit", "A", "A", "bob", 30, 0),
        ("mine", "A"),                       # include the transfer
        ("deliver",),
    ])
    assert sim.converged()
    bals = sim.balances("B")
    assert bals.get("bob") == 30
    assert bals.get("A") == 70


def test_competing_forks_resolve_deterministically():
    sim = Simulation(["A", "B"])
    sim.run([
        ("mine", "A"),
        ("mine", "B"),
        ("gossip", "A"),
        ("gossip", "B"),
        ("deliver",),
    ])
    assert sim.converged()

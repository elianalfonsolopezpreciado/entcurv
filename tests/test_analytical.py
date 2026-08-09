"""Checks entcurv's exact simulation against independently derived,
closed-form predictions for canonical states (product, Bell pair, GHZ,
W) -- calibration against known entanglement structure, not just
self-consistency of the code. Full derivations: docs/ANALYTICAL_RESULTS.md.
"""

from __future__ import annotations

import itertools
import math

import networkx as nx
import numpy as np
import pytest

from entcurv.canonical_states import bell_pair_state, ghz_state, product_state, w_state
from entcurv.curvature import MAX_SUBSYSTEM_QUBITS, ball, entropic_curvature
from entcurv.entropy import entropy_of_subset
from entcurv.graphs import binary_tree, ring


def binary_entropy(p: float) -> float:
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def test_product_state_zero_entropy_every_region():
    g = ring(8)
    state = product_state(g)
    for k in range(0, 5):
        for A in itertools.islice(itertools.combinations(g.nodes(), k), 5):
            assert entropy_of_subset(state, set(A)) == pytest.approx(0.0, abs=1e-10)


def test_bell_pair_entropy_matches_closed_form():
    g = ring(8)
    u, w = 0, 3
    state = bell_pair_state(g, u, w)
    for k in range(0, 6):
        for A in itertools.islice(itertools.combinations(g.nodes(), k), 8):
            A = set(A)
            expected = 1.0 if (u in A) != (w in A) else 0.0
            assert entropy_of_subset(state, A) == pytest.approx(expected, abs=1e-8)


def test_ghz_entropy_one_bit_every_nontrivial_subset():
    g = ring(7)
    state = ghz_state(g)
    n = g.number_of_nodes()
    for k in range(1, n):
        for A in itertools.combinations(g.nodes(), k):
            assert entropy_of_subset(state, set(A)) == pytest.approx(1.0, abs=1e-8)
    assert entropy_of_subset(state, set()) == pytest.approx(0.0, abs=1e-10)
    assert entropy_of_subset(state, set(g.nodes())) == pytest.approx(0.0, abs=1e-10)


def test_ghz_curvature_four_case_classification():
    """K_v(r) = 0 unless the ball sequence (r-1, r, r+1) crosses the
    proper-subset -> full-graph boundary, in which case it's exactly
    -1 (crossing between r, r+1) or +1 (crossing between r-1, r)."""
    g = ring(10)
    state = ghz_state(g)
    n = g.number_of_nodes()
    checked = 0
    for v in g.nodes():
        for r in range(1, 5):
            if len(ball(g, v, r + 1)) > MAX_SUBSYSTEM_QUBITS:
                continue
            sizes = [len(ball(g, v, rr)) for rr in (r - 1, r, r + 1)]
            case = tuple("full" if s == n else "proper" for s in sizes)
            expected = {
                ("proper", "proper", "proper"): 0,
                ("proper", "proper", "full"): -1,
                ("proper", "full", "full"): 1,
                ("full", "full", "full"): 0,
            }.get(case)
            assert expected is not None, f"unexpected ball-size case {case}"
            k = entropic_curvature(state, v, r)
            assert k == pytest.approx(expected, abs=1e-8)
            checked += 1
    assert checked > 0


def test_w_state_entropy_matches_binary_entropy_of_ball_fraction():
    g = ring(9)
    n = g.number_of_nodes()
    state = w_state(g)
    for k in range(0, n + 1):
        for A in itertools.islice(itertools.combinations(g.nodes(), k), 4):
            got = entropy_of_subset(state, set(A))
            expected = binary_entropy(k / n)
            assert got == pytest.approx(expected, abs=1e-8)


def test_w_state_curvature_matches_closed_form_from_ball_sizes():
    """K_v(r) = H(k(r+1)/N) - 2 H(k(r)/N) + H(k(r-1)/N), where k(r) is
    the *combinatorial* ball size |B_v(r)| -- a graph property entirely
    decoupled from any randomness."""
    for g in [ring(10), binary_tree(3)]:
        n = g.number_of_nodes()
        state = w_state(g)
        for v in list(g.nodes())[:5]:
            for r in range(1, 4):
                if len(ball(g, v, r + 1)) > MAX_SUBSYSTEM_QUBITS:
                    continue
                k_m1 = len(ball(g, v, r - 1))
                k_0 = len(ball(g, v, r))
                k_p1 = len(ball(g, v, r + 1))
                expected = (
                    binary_entropy(k_p1 / n) - 2 * binary_entropy(k_0 / n) + binary_entropy(k_m1 / n)
                )
                got = entropic_curvature(state, v, r)
                assert got == pytest.approx(expected, abs=1e-7)


def test_w_state_is_permutation_symmetric_regardless_of_build_order():
    """Building via a different node order must yield the identical
    physical state (up to which qubit index holds which amplitude) --
    checked here via S(A) depending only on |A|, already implied by the
    tests above, plus an explicit norm/determinism check."""
    g = ring(6)
    s1 = w_state(g, order=list(g.nodes()))
    s2 = w_state(g, order=list(reversed(list(g.nodes()))))
    assert np.linalg.norm(s1.psi) == pytest.approx(1.0, abs=1e-10)
    assert np.linalg.norm(s2.psi) == pytest.approx(1.0, abs=1e-10)
    # both must match the same closed form regardless of build order
    for A in [{0}, {0, 1}, {0, 2, 4}]:
        e1 = entropy_of_subset(s1, A)
        e2 = entropy_of_subset(s2, A)
        assert e1 == pytest.approx(e2, abs=1e-8)

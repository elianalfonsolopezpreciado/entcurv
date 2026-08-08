import numpy as np
import pytest

from entcurv import graphs
from entcurv.curvature import ball, curvature_map, entropic_curvature
from entcurv.linalg import haar_random_unitary
from entcurv.states import NetworkState


def test_ball_radius_zero_is_just_the_node():
    g = graphs.ring(6)
    assert ball(g, 0, 0) == {0}


def test_ball_grows_with_radius_on_ring():
    g = graphs.ring(8)
    b1 = ball(g, 0, 1)
    b2 = ball(g, 0, 2)
    assert b1 <= b2
    assert len(b1) == 3  # self + 2 neighbors
    assert len(b2) == 5


def test_product_state_has_zero_curvature_everywhere():
    g = graphs.ring(8)
    state = NetworkState(g)  # all |0>, no entanglement at all
    kmap = curvature_map(state, r=1)
    assert len(kmap) > 0
    for v, k in kmap.items():
        assert k == pytest.approx(0.0, abs=1e-9)


def test_local_unitary_does_not_change_curvature():
    """A unitary applied entirely within a region cannot change that
    region's reduced-state spectrum, so K_v must be unchanged by a purely
    local single-qubit rotation (no subsequent entangling evolution)."""
    g = graphs.ring(8)
    state = NetworkState(g)
    rng = np.random.default_rng(0)
    state.entangle_along_edges(rng, layers=2)

    before = curvature_map(state, r=1)
    state.random_local_rotation(3, np.random.default_rng(123))
    after = curvature_map(state, r=1)

    assert before.keys() == after.keys()
    for v in before:
        assert after[v] == pytest.approx(before[v], abs=1e-8)


def test_entropic_curvature_requires_positive_radius():
    g = graphs.ring(6)
    state = NetworkState(g)
    with pytest.raises(ValueError):
        entropic_curvature(state, 0, r=0)

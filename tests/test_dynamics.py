import numpy as np
import pytest

from entcurv import graphs
from entcurv.dynamics import propagation_experiment
from entcurv.states import NetworkState


def test_norm_preserved_under_entangle_and_quench_and_evolution():
    g = graphs.ring(6)
    state = NetworkState(g)
    rng = np.random.default_rng(0)
    state.entangle_along_edges(rng, layers=2)
    state.random_local_rotation(0, np.random.default_rng(1))
    assert np.linalg.norm(state.psi) == pytest.approx(1.0, abs=1e-9)


def test_propagation_experiment_step_zero_has_no_curvature_difference():
    g = graphs.ring(8)
    records = propagation_experiment(g, source_node=0, seed=42, init_layers=1, n_steps=3)
    step0 = [r for r in records if r["step"] == 0]
    assert len(step0) > 0
    for r in step0:
        # before any brickwork evolution, a purely local quench cannot
        # have changed any region's entropy yet (see dynamics.py docstring)
        assert r["delta_K"] == pytest.approx(0.0, abs=1e-8)


def test_propagation_experiment_produces_finite_records():
    g = graphs.ring(8)
    records = propagation_experiment(g, source_node=0, seed=1, init_layers=1, n_steps=3)
    assert len(records) > 0
    for r in records:
        assert np.isfinite(r["delta_K"])
        assert r["distance"] is not None
        assert r["distance"] >= 0


def test_propagation_experiment_reproducible_with_same_seed():
    g = graphs.ring(6)
    r1 = propagation_experiment(g, source_node=0, seed=99, init_layers=1, n_steps=2)
    r2 = propagation_experiment(g, source_node=0, seed=99, init_layers=1, n_steps=2)
    for a, b in zip(r1, r2):
        assert a["node"] == b["node"] and a["step"] == b["step"]
        assert a["delta_K"] == pytest.approx(b["delta_K"], abs=1e-12)

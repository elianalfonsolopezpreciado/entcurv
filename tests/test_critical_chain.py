"""Calibrates K_v against the exact ground state of the critical
transverse-field Ising chain, checked against the independently-known
Calabrese-Cardy CFT entanglement-scaling formula. See
docs/ANALYTICAL_RESULTS.md sec. 5 for the physics and
scripts/critical_chain_calibration.py for the figure this data feeds.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from entcurv.critical_chain import calabrese_cardy_entropy, tfim_ground_state
from entcurv.curvature import entropic_curvature
from entcurv.entropy import entropy_of_subset
from entcurv.graphs import ring


def test_ground_state_is_normalized():
    state = tfim_ground_state(ring(10))
    assert np.linalg.norm(state.psi) == pytest.approx(1.0, abs=1e-10)


def test_fitted_central_charge_converges_toward_exact_value():
    """Fitting S(l) = A * log2[(N/pi) sin(pi l / N)] + B should recover
    A -> c/3 = 1/6 for critical Ising (c=1/2) as N grows; finite-size
    corrections shrink the gap monotonically."""
    errors = []
    for n in (10, 14, 18):
        state = tfim_ground_state(ring(n))
        xs, ys = [], []
        for length in range(1, n // 2 + 1):
            S = entropy_of_subset(state, list(range(length)))
            x = math.log2((n / math.pi) * math.sin(math.pi * length / n))
            xs.append(x)
            ys.append(S)
        slope, _ = np.polyfit(xs, ys, 1)
        errors.append(abs(slope - 1 / 6))
    assert errors[-1] < 0.005, f"largest-N fit should be within 0.5% of the exact CFT value, got {errors[-1]}"
    assert errors[0] > errors[-1], "finite-size error should shrink as N grows"


def test_kv_matches_cft_formula_prediction():
    """K_v(r), computed exactly by entcurv, should match the K_v obtained
    by substituting the (asymptotic) Calabrese-Cardy formula into
    Definition 1 -- expect close agreement at r >= 2, where finite-size
    corrections to the leading CFT formula are smaller."""
    n = 18
    state = tfim_ground_state(ring(n))
    v0 = 0
    for r in (2, 3, 4):
        lengths = [2 * (r - 1) + 1, 2 * r + 1, 2 * (r + 1) + 1]
        cft_vals = [calabrese_cardy_entropy(n, l) for l in lengths]
        k_cft = cft_vals[2] - 2 * cft_vals[1] + cft_vals[0]
        k_exact = entropic_curvature(state, v0, r)
        assert k_exact == pytest.approx(k_cft, abs=5e-4)


def test_kv_is_translation_invariant_on_periodic_critical_chain():
    """A uniform (periodic) critical chain has no preferred node -- K_v
    should be identical (to floating-point precision) at every node,
    the "constant curvature" signature a known-bulk-geometry state
    should show."""
    n = 12
    state = tfim_ground_state(ring(n))
    values = [entropic_curvature(state, v, 1) for v in range(n)]
    assert np.std(values) < 1e-9
    assert all(v < 0 for v in values), "K_v should be uniformly negative in the bulk of a critical chain"

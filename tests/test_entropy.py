import math

import networkx as nx
import numpy as np
import pytest

from entcurv.entropy import entropy_of_subset, mutual_information, von_neumann_entropy
from entcurv.linalg import reduced_density_matrix
from entcurv.states import NetworkState

H = (1 / math.sqrt(2)) * np.array([[1, 1], [1, -1]], dtype=np.complex128)
CNOT = np.array(
    [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], dtype=np.complex128
)


def two_qubit_path_graph():
    g = nx.Graph()
    g.add_edge(0, 1)
    return g


def path_graph(n):
    return nx.path_graph(n)


def test_product_state_zero_entropy():
    g = path_graph(4)
    state = NetworkState(g)  # all |0>
    assert entropy_of_subset(state, {0, 1}) == pytest.approx(0.0, abs=1e-10)
    assert entropy_of_subset(state, {2}) == pytest.approx(0.0, abs=1e-10)


def test_bell_state_entropy_is_one_bit():
    state = NetworkState(two_qubit_path_graph())
    state.apply_node_gate(0, H)
    state.apply_edge_gate(0, 1, CNOT)
    s0 = entropy_of_subset(state, {0})
    s1 = entropy_of_subset(state, {1})
    assert s0 == pytest.approx(1.0, abs=1e-9)
    assert s1 == pytest.approx(1.0, abs=1e-9)
    # pure global state -> subset entropies must match (Schmidt symmetry)
    assert s0 == pytest.approx(s1, abs=1e-9)


def test_ghz_state_any_nontrivial_cut_is_one_bit():
    n = 5
    g = path_graph(n)
    state = NetworkState(g)
    state.apply_node_gate(0, H)
    for i in range(n - 1):
        state.apply_edge_gate(i, i + 1, CNOT)
    for k in range(1, n):
        subset = set(range(k))
        s = entropy_of_subset(state, subset)
        assert s == pytest.approx(1.0, abs=1e-9), f"cut at k={k} gave {s}"


def test_mutual_information_nonnegative_and_symmetric():
    n = 6
    g = path_graph(n)
    state = NetworkState(g)
    state.apply_node_gate(0, H)
    for i in range(n - 1):
        state.apply_edge_gate(i, i + 1, CNOT)
    rng = np.random.default_rng(0)
    from entcurv.linalg import haar_random_unitary

    state.apply_edge_gate(2, 3, haar_random_unitary(4, rng))
    a, b = {0, 1}, {4, 5}
    i_ab = mutual_information(state, a, b)
    i_ba = mutual_information(state, b, a)
    assert i_ab == pytest.approx(i_ba, abs=1e-9)
    assert i_ab >= -1e-9


def test_reduced_density_matrix_is_trace_one_hermitian():
    n = 4
    state = NetworkState(path_graph(n))
    rng = np.random.default_rng(1)
    from entcurv.linalg import haar_random_unitary

    for a, b in state.graph.edges():
        state.apply_edge_gate(a, b, haar_random_unitary(4, rng))
    rho = reduced_density_matrix(state.psi, n, [0, 2])
    assert np.trace(rho).real == pytest.approx(1.0, abs=1e-9)
    assert np.allclose(rho, rho.conj().T, atol=1e-9)
    eigvals = np.linalg.eigvalsh(rho)
    assert np.all(eigvals > -1e-9)


def test_von_neumann_entropy_handles_pure_state_rho():
    rho = np.array([[1.0, 0.0], [0.0, 0.0]], dtype=np.complex128)
    assert von_neumann_entropy(rho) == pytest.approx(0.0, abs=1e-12)

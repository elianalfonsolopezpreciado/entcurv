"""Exact ground state of the critical transverse-field Ising chain, used
to calibrate K_v against a state with an independently, analytically
known entanglement scaling law (Calabrese-Cardy CFT prediction) -- the
strongest calibration target this repository attempts, and the one
closest to "a state with known bulk-like structure" in the sense the
literature this paper engages with (Vidal 2007; Swingle 2012; Czech,
Lamprou, McCandlish & Sully 2016) uses.

We use the *exact* ground state (sparse exact diagonalization), not a
MERA approximation to it. MERA is a variational *ansatz* for preparing
this same state; using the exact state instead avoids introducing a
second, separately-fallible source of approximation error (MERA
optimizer convergence) on top of the one thing we actually want to test
(does K_v, computed by entcurv's existing exact machinery, reproduce the
independently-known CFT entanglement-scaling law on this state).

Hamiltonian (periodic, critical point h=J):
    H = -J sum_i Z_i Z_{i+1} - h sum_i X_i,   h = J
Built directly in the computational (Z) basis via bit manipulation
(standard exact-diagonalization technique for spin chains), not via
repeated sparse Kronecker products, which is asymptotically much slower
for N above ~12.
"""

from __future__ import annotations

import math

import networkx as nx
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import eigsh

from .graphs import ring
from .states import NetworkState


def _tfim_hamiltonian_sparse(n: int, J: float = 1.0, h: float = 1.0) -> sp.csr_matrix:
    dim = 2**n
    rows_diag = np.arange(dim)
    # -J * sum_i Z_i Z_{i+1} (periodic): diagonal in the Z basis.
    diag = np.zeros(dim)
    bits = (rows_diag[:, None] >> np.arange(n)[None, :]) & 1  # dim x n, bit i = spin at site i (0/1)
    spins = 1 - 2 * bits  # 0 -> +1, 1 -> -1
    for i in range(n):
        j = (i + 1) % n
        diag -= J * spins[:, i] * spins[:, j]

    # -h * sum_i X_i: flips bit i, off-diagonal, amplitude -h. Build the
    # full set of (row, col, data) triplets for all n field terms at once
    # (n * dim entries) rather than mutating a sparse matrix in place,
    # which is both correct (avoids a scipy sparse += broadcasting
    # limitation) and far faster for n above ~12.
    all_rows = np.tile(rows_diag, n)
    all_cols = np.concatenate([rows_diag ^ (1 << i) for i in range(n)])
    all_data = np.full(n * dim, -h)

    H_offdiag = sp.coo_matrix((all_data, (all_rows, all_cols)), shape=(dim, dim)).tocsr()
    H = sp.diags(diag, format="csr") + H_offdiag
    return H


def tfim_ground_state(graph: nx.Graph, J: float = 1.0, h: float = 1.0) -> NetworkState:
    """Ground state of the critical (h=J) transverse-field Ising model on
    ``graph`` (must be a ring -- the model and the Calabrese-Cardy
    comparison below assume a periodic 1D chain), returned as a
    NetworkState with ``psi`` set directly (no gates applied)."""
    n = graph.number_of_nodes()
    if not all(graph.degree(v) == 2 for v in graph.nodes()):
        raise ValueError("tfim_ground_state expects a ring graph (periodic 1D chain)")
    H = _tfim_hamiltonian_sparse(n, J=J, h=h)
    _, vecs = eigsh(H, k=1, which="SA")
    psi = vecs[:, 0].astype(np.complex128)
    psi /= np.linalg.norm(psi)
    state = NetworkState(graph)
    state.psi = psi
    return state


def calabrese_cardy_entropy(n: int, length: int, central_charge: float = 0.5) -> float:
    """S(length) predicted by the Calabrese-Cardy CFT formula for a
    contiguous interval of ``length`` sites in a periodic critical chain
    of ``n`` sites, in bits, UP TO an unknown additive non-universal
    constant (which cancels exactly in the discrete second difference
    K_v is built from, so it is omitted here rather than fit).

    S(l) = (c/3) * log2[(n/pi) * sin(pi * l / n)]
    """
    if length <= 0 or length >= n:
        return 0.0
    return (central_charge / 3.0) * math.log2((n / math.pi) * math.sin(math.pi * length / n))

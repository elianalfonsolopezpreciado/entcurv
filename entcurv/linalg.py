"""Low-level statevector linear algebra: gate application and reduced
density matrices for an N-qubit system stored as a single dense complex
vector of length 2**N.

This is exact-diagonalization territory, not a bond-dimension-limited
tensor network contraction. It is exact and simple to verify, at the cost
of scaling as 2**N in memory/time -- see the README for why that tradeoff
was made on CPU-only hardware, and the practical size limits it implies.
"""

from __future__ import annotations

import numpy as np

# Above this many qubits in a subsystem, eigh on the 2**k x 2**k reduced
# density matrix becomes too slow/memory-hungry for this CPU-only, ~15 GB
# RAM environment. At k=13 the matrix itself is 2**13 x 2**13 complex128
# (~1.1 GB); eigh's internal scratch space is comparable, which stays
# comfortably inside budget even with other data structures alive. Each
# +1 here roughly doubles both memory and wall-clock time, so this is a
# hard ceiling, not a tuning knob to raise casually.
MAX_SUBSYSTEM_QUBITS = 13


def zero_state(n: int) -> np.ndarray:
    psi = np.zeros(2**n, dtype=np.complex128)
    psi[0] = 1.0
    return psi


def haar_random_unitary(dim: int, rng: np.random.Generator) -> np.ndarray:
    """Haar-random unitary via QR decomposition of a complex Ginibre matrix."""
    z = (rng.standard_normal((dim, dim)) + 1j * rng.standard_normal((dim, dim)))
    q, r = np.linalg.qr(z)
    d = np.diagonal(r)
    ph = d / np.abs(d)
    return q * ph  # broadcast column phase correction


def apply_gate(psi: np.ndarray, n: int, targets: list[int], u: np.ndarray) -> np.ndarray:
    """Apply a unitary ``u`` (shape (2**k, 2**k)) acting on qubit indices
    ``targets`` (0-indexed into an n-qubit statevector) to ``psi``."""
    k = len(targets)
    other = [i for i in range(n) if i not in targets]
    perm = list(targets) + other
    psi_t = np.transpose(psi.reshape([2] * n), perm).reshape(2**k, -1)
    psi_t = u @ psi_t
    psi_t = psi_t.reshape([2] * n)
    inv_perm = np.argsort(perm)
    psi_t = np.transpose(psi_t, inv_perm)
    return psi_t.reshape(-1)


def reduced_density_matrix(psi: np.ndarray, n: int, subset_indices: list[int]) -> np.ndarray:
    """Reduced density matrix on ``subset_indices`` obtained by tracing out
    the complementary qubits of the pure state ``psi``."""
    subset = sorted(subset_indices)
    k = len(subset)
    if k > MAX_SUBSYSTEM_QUBITS:
        raise ValueError(
            f"subsystem has {k} qubits > MAX_SUBSYSTEM_QUBITS={MAX_SUBSYSTEM_QUBITS}; "
            "reduce network size or ball radius"
        )
    other = [i for i in range(n) if i not in subset]
    perm = subset + other
    m = np.transpose(psi.reshape([2] * n), perm).reshape(2**k, 2 ** (n - k))
    return m @ m.conj().T

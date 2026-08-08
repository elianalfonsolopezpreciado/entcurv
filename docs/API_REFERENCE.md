# API reference

Every public function and class in `entcurv/`, organized by module. This
is a reference, not a tutorial — see
[RUNNING_EXPERIMENTS.md](RUNNING_EXPERIMENTS.md) for usage walkthroughs
and [PHYSICS_MODEL.md](PHYSICS_MODEL.md) for the reasoning behind each
piece.

## `entcurv.graphs`

Graph generators. Every function returns a connected `networkx.Graph`
with nodes relabeled to consecutive integers `0..N-1`
(`ordering="sorted"`), so downstream code (`NetworkState`, `ibm_validation`)
never has to deal with non-integer or non-consecutive node labels.
Disconnected samples are reduced to their largest connected component.

| Function | Signature | Notes |
|---|---|---|
| `ring` | `(n: int) -> nx.Graph` | Cycle graph, `n` nodes. |
| `square_lattice` | `(rows: int, cols: int, periodic: bool = False) -> nx.Graph` | `nx.grid_2d_graph`. |
| `hex_lattice` | `(rows: int, cols: int) -> nx.Graph` | `nx.hexagonal_lattice_graph`. |
| `binary_tree` | `(depth: int) -> nx.Graph` | `nx.balanced_tree(r=2, h=depth)`. |
| `erdos_renyi` | `(n: int, p: float, seed: int \| None = None) -> nx.Graph` | Resamples (up to 50 tries) until connected. |
| `random_regular` | `(n: int, d: int, seed: int \| None = None) -> nx.Graph` | `nx.random_regular_graph(d, n, seed)`. |
| `GENERATORS` | `dict[str, callable]` | `{"ring": ring, "square": square_lattice, "hex": hex_lattice, "tree": binary_tree, "er": erdos_renyi, "regular": random_regular}` — used by the CLI's `--topology` flag. |

## `entcurv.states`

```python
class NetworkState:
    MAX_NETWORK_QUBITS = 18   # module-level constant, imported from entcurv.states

    def __init__(self, graph: nx.Graph): ...
    def copy(self) -> "NetworkState": ...
    def apply_node_gate(self, node, u: np.ndarray) -> None: ...
    def apply_edge_gate(self, u_node, v_node, u: np.ndarray) -> None: ...
    def entangle_along_edges(self, rng: np.random.Generator, layers: int = 1) -> None: ...
    def random_local_rotation(self, node, rng: np.random.Generator) -> np.ndarray: ...
```

- **`__init__(graph)`**: stores `graph`, `nodes = list(graph.nodes())`,
  `index = {node: position}`, `n = len(nodes)`; raises `ValueError` if
  `n > MAX_NETWORK_QUBITS`; initializes `psi` to `|0...0>`.
- **`copy()`**: shallow-copies everything (graph/nodes/index are shared,
  read-only), deep-copies `psi`. Cheap — this is what makes paired
  control/quenched trajectories affordable.
- **`apply_node_gate(node, u)`**: applies a `2x2` unitary `u` to the qubit
  at `node`.
- **`apply_edge_gate(u_node, v_node, u)`**: applies a `4x4` unitary `u` to
  the qubits at `u_node` and `v_node`, in that order (see
  [PHYSICS_MODEL.md](PHYSICS_MODEL.md) and
  [IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md) for why this
  ordering matters when translating to another framework like Qiskit).
- **`entangle_along_edges(rng, layers=1)`**: for `layers` passes over
  `graph.edges()`, applies one fresh Haar-random `U(4)` gate per edge.
- **`random_local_rotation(node, rng)`**: applies (and returns) one
  Haar-random `U(2)` gate at `node` — this is the "quench."

## `entcurv.linalg`

Low-level dense-statevector linear algebra. Nothing here is
`NetworkState`-aware; everything operates on raw `np.ndarray` psi vectors
and explicit qubit-index lists.

| Function | Signature | Notes |
|---|---|---|
| `zero_state` | `(n: int) -> np.ndarray` | `\|0...0>`, length `2**n` complex128. |
| `haar_random_unitary` | `(dim: int, rng: np.random.Generator) -> np.ndarray` | QR decomposition of a complex Ginibre matrix + diagonal-phase correction (Mezzadri 2007). |
| `apply_gate` | `(psi: np.ndarray, n: int, targets: list[int], u: np.ndarray) -> np.ndarray` | Applies `u` (shape `(2**k, 2**k)`) to qubit indices `targets`; returns the new statevector. |
| `reduced_density_matrix` | `(psi: np.ndarray, n: int, subset_indices: list[int]) -> np.ndarray` | Exact partial trace; raises `ValueError` if `len(subset) > MAX_SUBSYSTEM_QUBITS`. |
| `MAX_SUBSYSTEM_QUBITS` | `int = 13` | The real ceiling — see ARCHITECTURE.md. |

`apply_gate`'s qubit-ordering convention (important if you interoperate
with another framework): `targets[0]` is the tensor-product-major axis of
`u`'s basis, i.e. for a 2-qubit gate on `targets=[a, b]`, `u` is expressed
in the basis `|a>|b>` with `a` more significant. This is the standard
row-major / "first index most significant" NumPy `reshape` convention,
and it differs from Qiskit's little-endian `qargs` convention — see
[IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md) for the empirically
verified fix.

## `entcurv.entropy`

| Function | Signature | Notes |
|---|---|---|
| `von_neumann_entropy` | `(rho: np.ndarray, base: float = 2.0) -> float` | Eigendecomposes `rho` (`eigvalsh`), drops eigenvalues `<= 1e-12`, returns entropy in the given log base (default: bits). |
| `entropy_of_subset` | `(state, nodes) -> float` | `S(A)` for `NetworkState state` and node iterable `nodes`. Returns `0.0` for the empty set or the whole system (a pure global state has zero entropy by construction). |
| `mutual_information` | `(state, nodes_a, nodes_b) -> float` | `I(A:B) = S(A) + S(B) - S(A∪B)`; raises `ValueError` if `A` and `B` overlap. |

## `entcurv.curvature`

| Function | Signature | Notes |
|---|---|---|
| `ball` | `(graph: nx.Graph, v, r: int) -> set` | Graph-distance ball of radius `r` around `v` (empty set if `r < 0`). |
| `ball_entropy_profile` | `(state, v, r_max: int) -> list[float]` | `[S(B_v(0)), ..., S(B_v(r_max))]`; raises `ValueError` if any ball exceeds `MAX_SUBSYSTEM_QUBITS`. |
| `entropic_curvature` | `(state, v, r: int = 1) -> float` | `K_v(r)`; raises `ValueError` if `r < 1`. |
| `curvature_map` | `(state, r: int = 1) -> dict` | `{node: K_v(r)}` for every node whose radius-`(r+1)` ball fits within `MAX_SUBSYSTEM_QUBITS`; over-sized nodes are omitted, not approximated. |

## `entcurv.dynamics`

| Function | Signature | Notes |
|---|---|---|
| `local_quench` | `(state, node, rng) -> None` | Thin wrapper around `state.random_local_rotation`. |
| `edge_matchings` | `(graph: nx.Graph) -> list[list[tuple]]` | Partitions `graph`'s edges into vertex-disjoint matchings via greedy coloring of the line graph; each matching is one causal "layer." |
| `brickwork_layer` | `(state, rng, edges) -> None` | Applies one fresh Haar-random `U(4)` gate to each edge in `edges` (must be a matching). |
| `propagation_experiment` | `(graph, source_node, seed, init_layers=2, n_steps=6, curvature_radius=1) -> list[dict]` | The full paired control/quenched experiment; see below. |

### `propagation_experiment` in detail

```python
def propagation_experiment(
    graph: nx.Graph,
    source_node,
    seed: int,
    init_layers: int = 2,
    n_steps: int = 6,
    curvature_radius: int = 1,
) -> list[dict]:
```

Returns a flat list of records `{step, node, distance, delta_K}`, one per
`(step, node)` pair present in both the control and quenched curvature
maps at that step (nodes omitted from either map due to the
`MAX_SUBSYSTEM_QUBITS` cap are skipped for that step). `distance` is the
graph distance from `node` to `source_node`, computed once via
`nx.single_source_shortest_path_length`. `delta_K` is
`abs(K_v_quenched - K_v_control)`.

Full behavior is specified in [PHYSICS_MODEL.md](PHYSICS_MODEL.md)
sections 6–7; this table is the call signature, that document is the
"why."

## `scripts.run_experiment` (CLI, not a library module)

See [RUNNING_EXPERIMENTS.md](RUNNING_EXPERIMENTS.md) for the full flag
reference; it is a thin wrapper: parse args → build a graph via
`entcurv.graphs` → call `propagation_experiment` → save CSV → render a
two-panel PNG (mean `|delta_K|` vs. distance per step, and the
propagation front vs. step).

## `ibm_validation` (optional, real-hardware pipeline)

See [IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md) for the full
walkthrough of this package; brief signatures below.

| Module | Key entry points |
|---|---|
| `config` | `get_ibm_token() -> str` — loads `.env`, raises if missing. |
| `translate` | `TrajectoryPlan(graph, source_node, seed, init_layers, n_steps)` (dataclass; captures the exact gate sequence once); `build_circuit(plan, upto_step, quenched, measure=True) -> QuantumCircuit`; `build_all_circuits(plan) -> dict[str, QuantumCircuit]`. |
| `reference` | `z_expectations(state) -> dict[node, float]`; `build_state(plan, upto_step, quenched) -> NetworkState`; `ideal_trajectory(plan, curvature_radius=1) -> list[dict]` (exact `Z_v` and `K_v` per step/trajectory). |
| `local_check` | `node_z_from_counts(counts, n, node) -> float`; `run(...)` — the free pre-hardware verification pipeline. |
| `noisy_rehearsal` | `run(fake_name="fake_marrakesh", ...)` — free noise preview against real calibration data. |
| `submit_real` | `get_service() -> QiskitRuntimeService`; `pick_backend(service, preferred) -> Backend`; `plan_job(...) -> tuple` (builds + transpiles, no network cost); `print_report(report)`; `submit(confirm: bool, **plan_kwargs)` — the only function that spends real QPU time, and only when `confirm=True`. |
| `make_paper_figure` | `make_figure(csv_path: str) -> None` — regenerates `paper_latex_source/paper/figures/ibm_hardware_validation.png` from a completed run's saved CSV. |

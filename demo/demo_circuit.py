"""A tiny 'hello, superposition' demo.

Builds a 2-qubit Bell state (Hadamard + CNOT), runs it on the local Aer
simulator, prints the measurement counts, and saves a histogram to
``demo/output/bell_state.png``.

This is the gentle on-ramp before the real show in ``grover_cracker.py``.
Runs on modern Qiskit (>= 1.0), where ``Aer`` and ``execute`` were removed
from the top-level namespace in favour of ``qiskit_aer.AerSimulator``.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless: write PNGs without popping a window

from qiskit import QuantumCircuit, transpile
from qiskit.visualization import plot_histogram
from qiskit_aer import AerSimulator


def build_bell_circuit() -> QuantumCircuit:
    """Return a 2-qubit circuit that prepares the |Phi+> Bell state."""
    qc = QuantumCircuit(2)
    qc.h(0)          # put qubit 0 into superposition
    qc.cx(0, 1)      # entangle qubit 1 with qubit 0
    qc.measure_all()
    return qc


def main() -> None:
    qc = build_bell_circuit()
    print("Circuit:")
    print(qc.draw(output="text"))

    simulator = AerSimulator()
    compiled = transpile(qc, simulator)
    result = simulator.run(compiled, shots=1024).result()
    counts = result.get_counts()

    print("\nMeasurement results:", counts)
    print("(Expect a roughly 50/50 split between '00' and '11' — the two")
    print(" qubits are correlated, which is entanglement in action.)")

    out_dir = Path(__file__).resolve().parent / "output"
    out_dir.mkdir(exist_ok=True)
    fig = plot_histogram(counts, title="Bell state |Phi+> measurements")
    fig.savefig(out_dir / "bell_state.png", dpi=150, bbox_inches="tight")
    print(f"\nSaved histogram -> {out_dir / 'bell_state.png'}")


if __name__ == "__main__":
    main()

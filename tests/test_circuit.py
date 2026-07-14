"""Tests for the Grover circuit construction in :mod:`grover_cracker`.

We inspect circuit structure (qubit width, presence of measurements, iteration
scaling) without running the simulator, so these stay fast and deterministic.
"""

import pytest
from qiskit import QuantumCircuit

import grover_cracker as gc


class TestBuildGroverCircuit:
    @pytest.mark.parametrize("secret", ["0", "1", "01", "1011", "10101"])
    def test_qubit_count_matches_secret_length(self, secret):
        qc = gc.build_grover_circuit(secret)
        assert qc.num_qubits == len(secret)

    def test_returns_quantum_circuit(self):
        assert isinstance(gc.build_grover_circuit("101"), QuantumCircuit)

    def test_has_measurements(self):
        qc = gc.build_grover_circuit("10")
        op_names = {instr.operation.name for instr in qc.data}
        assert "measure" in op_names

    def test_defaults_to_optimal_iterations(self):
        # More Grover iterations means more oracle+diffuser blocks, hence more
        # gates. A larger search space (optimal count grows) must not shrink
        # the circuit.
        small = gc.build_grover_circuit("01")           # optimal = 2
        big = gc.build_grover_circuit("0101")           # optimal = 3
        assert big.size() > small.size()

    def test_explicit_iterations_scale_depth(self):
        one = gc.build_grover_circuit("101", iterations=1)
        three = gc.build_grover_circuit("101", iterations=3)
        assert three.size() > one.size()

    def test_zero_iterations_is_just_superposition(self):
        # No oracle/diffuser rounds: only the initial Hadamards plus the
        # terminating measurement remain.
        qc = gc.build_grover_circuit("111", iterations=0)
        op_names = [instr.operation.name for instr in qc.data]
        assert "h" in op_names
        assert "measure" in op_names


class TestMultiControlledZ:
    def test_single_qubit_is_plain_z(self):
        qc = QuantumCircuit(1)
        gc._multi_controlled_z(qc, 1)
        names = [instr.operation.name for instr in qc.data]
        assert names == ["z"]

    def test_multi_qubit_wraps_a_controlled_x_in_hadamards(self):
        # The all-ones Z is synthesised as H . (multi-controlled X) . H on the
        # last qubit. Qiskit renders the controlled-X as ``ccx`` for two
        # controls and ``mcx`` for more, so accept either spelling.
        qc = QuantumCircuit(4)
        gc._multi_controlled_z(qc, 4)
        names = [instr.operation.name for instr in qc.data]
        assert names[0] == "h" and names[-1] == "h"
        assert any(name in {"mcx", "ccx"} for name in names)

    def test_three_qubit_uses_toffoli(self):
        qc = QuantumCircuit(3)
        gc._multi_controlled_z(qc, 3)
        names = [instr.operation.name for instr in qc.data]
        assert any(name in {"mcx", "ccx"} for name in names)


class TestMarkSecret:
    def test_x_gates_wrap_zero_positions(self):
        # Secret "010" has zeros at positions 0 and 2, so two X gates should be
        # applied before the oracle and two after (four total).
        qc = QuantumCircuit(3)
        gc._mark_secret(qc, "010")
        x_count = sum(1 for instr in qc.data if instr.operation.name == "x")
        assert x_count == 4

    def test_all_ones_secret_needs_no_x_gates(self):
        qc = QuantumCircuit(3)
        gc._mark_secret(qc, "111")
        x_count = sum(1 for instr in qc.data if instr.operation.name == "x")
        assert x_count == 0

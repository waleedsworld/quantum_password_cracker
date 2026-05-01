"""Run the same Bell-state circuit on *real* IBM Quantum hardware.

Updated for the modern stack: the old ``qiskit.IBMQ`` provider was retired,
so this uses ``qiskit-ibm-runtime`` and its ``SamplerV2`` primitive. You need
a free IBM Quantum account (https://quantum.ibm.com) and an API token.

Save your token once:

    python -c "from qiskit_ibm_runtime import QiskitRuntimeService; \\
        QiskitRuntimeService.save_account(channel='ibm_quantum', token='YOUR_TOKEN')"

Then:  python run_on_ibm.py

Heads up: real quantum devices are shared, so your job may sit in a queue for
a while, and the results will show a little noise (that's the hardware being
gloriously imperfect). If you just want instant results, use the local
simulator in ``demo_circuit.py`` instead.
"""

from qiskit import QuantumCircuit


def build_bell_circuit() -> QuantumCircuit:
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    qc.measure_all()
    return qc


def main() -> None:
    try:
        from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
        from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
    except ImportError:
        raise SystemExit(
            "This script needs the IBM Runtime client. Install it with:\n"
            "    pip install qiskit-ibm-runtime"
        )

    # Uses the account you saved with QiskitRuntimeService.save_account(...)
    service = QiskitRuntimeService()

    # Grab the least-busy real device with enough qubits.
    backend = service.least_busy(operational=True, simulator=False, min_num_qubits=2)
    print(f"Using backend: {backend.name}")

    qc = build_bell_circuit()

    # Circuits must be compiled to the device's native gates + layout.
    pm = generate_preset_pass_manager(optimization_level=1, backend=backend)
    isa_circuit = pm.run(qc)

    sampler = SamplerV2(mode=backend)
    job = sampler.run([isa_circuit], shots=1024)
    print(f"Submitted job {job.job_id()} — waiting for the queue...")

    result = job.result()
    counts = result[0].data.meas.get_counts()
    print("Measurement results:", counts)


if __name__ == "__main__":
    main()

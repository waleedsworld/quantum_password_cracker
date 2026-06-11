"""Quantum Password Cracker — a working Grover's-algorithm search.

The README has always *promised* Grover's algorithm; this module actually
delivers it. Given a secret bit-string (think: a tiny password or PIN), it
builds a Grover search that amplifies the amplitude of the matching state and
recovers the secret with high probability — using only ~O(sqrt(N)) calls to
the oracle, versus the ~O(N) checks a classical brute-forcer needs.

Nothing here breaks real cryptography: it's a teaching model that runs on a
local simulator with a handful of qubits. But the *shape* of the speedup is
the genuine article, and you can watch the probabilities pile up on the
correct answer.

Usage examples
--------------
    # Crack an explicit secret bit-string:
    python grover_cracker.py --secret 1011

    # Crack a random n-bit secret and save the histogram:
    python grover_cracker.py --bits 4 --plot out.png

    # Crack a numeric PIN (encoded as bits automatically):
    python grover_cracker.py --pin 13 --bits 5

    # Launch the interactive terminal UI (needs `pip install textual`):
    python grover_cracker.py --tui
"""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path
from typing import Dict

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator


def _mark_secret(qc: QuantumCircuit, secret: str) -> None:
    """Apply a phase oracle that flips the sign of the |secret> amplitude.

    We surround a multi-controlled-Z with X gates on the qubits where the
    secret bit is 0, so the controls all read 1 exactly for the target state.
    """
    n = len(secret)
    zero_positions = [i for i, b in enumerate(secret) if b == "0"]
    for i in zero_positions:
        qc.x(i)
    _multi_controlled_z(qc, n)
    for i in zero_positions:
        qc.x(i)


def _multi_controlled_z(qc: QuantumCircuit, n: int) -> None:
    """Apply a Z that fires only on the all-ones state |11...1>."""
    if n == 1:
        qc.z(0)
    else:
        qc.h(n - 1)
        qc.mcx(list(range(n - 1)), n - 1)
        qc.h(n - 1)


def _diffuser(qc: QuantumCircuit, n: int) -> None:
    """Grover diffusion operator — reflect amplitudes about their mean."""
    qc.h(range(n))
    qc.x(range(n))
    _multi_controlled_z(qc, n)
    qc.x(range(n))
    qc.h(range(n))


def optimal_iterations(n: int) -> int:
    """Return the near-optimal number of Grover iterations for one marked
    item in a 2**n search space: round(pi/4 * sqrt(N))."""
    N = 2 ** n
    return max(1, round((math.pi / 4) * math.sqrt(N)))


def build_grover_circuit(secret: str, iterations: int | None = None) -> QuantumCircuit:
    """Build the full Grover search circuit for a given secret bit-string."""
    n = len(secret)
    if iterations is None:
        iterations = optimal_iterations(n)

    qc = QuantumCircuit(n)
    qc.h(range(n))  # start in a uniform superposition over all 2**n guesses

    for _ in range(iterations):
        _mark_secret(qc, secret)
        _diffuser(qc, n)

    qc.measure_all()
    return qc


def crack(secret: str, shots: int = 2048, iterations: int | None = None) -> Dict:
    """Run Grover's search for ``secret`` and report what came back.

    Returns a dict with the recovered guess, whether it matched, the success
    probability, the iteration count, and the full measurement histogram.
    """
    n = len(secret)
    if iterations is None:
        iterations = optimal_iterations(n)

    qc = build_grover_circuit(secret, iterations)
    simulator = AerSimulator()
    compiled = transpile(qc, simulator)
    result = simulator.run(compiled, shots=shots).result()
    raw_counts = result.get_counts()

    # Qiskit reports bit-strings little-endian (qubit n-1 leftmost), so reverse
    # each key to line it back up with our secret's left-to-right ordering.
    counts = {key[::-1]: value for key, value in raw_counts.items()}

    best = max(counts, key=counts.get)
    probability = counts[best] / shots
    return {
        "secret": secret,
        "recovered": best,
        "success": best == secret,
        "probability": probability,
        "iterations": iterations,
        "search_space": 2 ** n,
        "counts": counts,
    }


def _pin_to_bits(pin: int, bits: int) -> str:
    if pin < 0 or pin >= 2 ** bits:
        raise SystemExit(f"PIN {pin} does not fit in {bits} bits (0..{2**bits - 1}).")
    return format(pin, f"0{bits}b")


def _parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Recover a secret bit-string with Grover's quantum search."
    )
    group = p.add_mutually_exclusive_group()
    group.add_argument("--secret", help="explicit secret bit-string, e.g. 1011")
    group.add_argument("--pin", type=int, help="secret as an integer PIN (needs --bits)")
    p.add_argument("--bits", type=int, default=4,
                   help="bit-width when using --pin or a random secret (default: 4)")
    p.add_argument("--shots", type=int, default=2048, help="measurement shots (default: 2048)")
    p.add_argument("--iterations", type=int, default=None,
                   help="override Grover iterations (default: the optimal count)")
    p.add_argument("--plot", metavar="PATH", default=None,
                   help="save the measurement histogram to this PNG path")
    p.add_argument("--seed", type=int, default=None, help="seed for the random secret")
    p.add_argument("--tui", action="store_true",
                   help="launch the interactive terminal UI (needs `pip install textual`)")
    return p.parse_args(argv)


def main(argv=None) -> None:
    args = _parse_args(argv)

    if args.tui:
        from grover_tui import run as run_tui
        run_tui()
        return

    if args.secret is not None:
        secret = args.secret.strip()
        if any(c not in "01" for c in secret) or not secret:
            raise SystemExit("--secret must be a non-empty string of 0s and 1s.")
    elif args.pin is not None:
        secret = _pin_to_bits(args.pin, args.bits)
    else:
        if args.seed is not None:
            random.seed(args.seed)
        secret = "".join(random.choice("01") for _ in range(args.bits))
        print(f"(No secret given — rolled a random {args.bits}-bit one to crack.)")

    n = len(secret)
    if n > 12:
        raise SystemExit(
            f"{n} qubits is a lot to simulate on a laptop; keep it <= 12 for a snappy demo."
        )

    print(f"Secret to crack : {secret}  (search space = 2^{n} = {2**n} possibilities)")
    classical_guesses = 2 ** n // 2 or 1
    print(f"Classical brute force would need ~{classical_guesses} guesses on average.")

    outcome = crack(secret, shots=args.shots, iterations=args.iterations)

    print(f"Grover iterations: {outcome['iterations']} "
          f"(~sqrt(N), the quantum shortcut)")
    print(f"Recovered guess  : {outcome['recovered']}")
    print(f"Success          : {'YES' if outcome['success'] else 'no'} "
          f"({outcome['probability'] * 100:.1f}% of shots landed on it)")

    if args.plot:
        import matplotlib
        matplotlib.use("Agg")
        from qiskit.visualization import plot_histogram

        out_path = Path(args.plot)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig = plot_histogram(
            outcome["counts"],
            title=f"Grover search for secret {secret}",
            sort="value_desc",
        )
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved histogram  -> {out_path}")


if __name__ == "__main__":
    main()

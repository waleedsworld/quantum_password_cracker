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

    # Crack several secrets at once (multi-solution oracle):
    python grover_cracker.py --secret 1011,0100

    # Watch the amplitude climb and fall as iterations increase:
    python grover_cracker.py --secret 1011 --scan --plot scan.png

    # Launch the interactive terminal UI (needs `pip install textual`):
    python grover_cracker.py --tui
"""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path
from typing import Dict, List, Sequence, Union

SecretSpec = Union[str, Sequence[str]]

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator


def _normalize_secrets(secret: SecretSpec) -> List[str]:
    """Coerce a secret spec into a de-duplicated list of equal-width bit-strings.

    Accepts a single bit-string, a comma-separated string (``"1011,0100"``), or
    any sequence of bit-strings. Every entry must be the same length so they all
    live in the same 2**n search space, which the multi-solution oracle needs.
    """
    if isinstance(secret, str):
        parts = [s.strip() for s in secret.split(",") if s.strip()]
    else:
        parts = [s.strip() for s in secret]
    if not parts:
        raise ValueError("no secret bit-strings supplied")
    for s in parts:
        if not s or any(c not in "01" for c in s):
            raise ValueError(f"secret {s!r} must be a non-empty string of 0s and 1s")
    width = len(parts[0])
    if any(len(s) != width for s in parts):
        raise ValueError("all secrets must share the same bit-width")
    # Preserve order while dropping duplicates so a repeated secret isn't marked
    # (and counted) twice.
    seen: Dict[str, None] = {}
    for s in parts:
        seen.setdefault(s, None)
    return list(seen)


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


def _mark_secrets(qc: QuantumCircuit, secrets: Sequence[str]) -> None:
    """Phase-mark every target state for a multi-solution search.

    Each secret's phase oracle is a diagonal operation, so chaining them flips
    the sign of every marked state independently — exactly what Grover needs
    when the search space hides more than one valid password.
    """
    for secret in secrets:
        _mark_secret(qc, secret)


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


def optimal_iterations(n: int, num_solutions: int = 1) -> int:
    """Return the near-optimal number of Grover iterations.

    For ``M`` marked items in a 2**n search space the sweet spot is
    ``round((pi/4) * sqrt(N/M))`` — the more valid answers there are, the fewer
    iterations you need before the amplitude peaks.
    """
    N = 2 ** n
    m = max(1, num_solutions)
    return max(1, round((math.pi / 4) * math.sqrt(N / m)))


def build_grover_circuit(secret: SecretSpec,
                         iterations: int | None = None) -> QuantumCircuit:
    """Build the full Grover search circuit for one or more secret bit-strings."""
    secrets = _normalize_secrets(secret)
    n = len(secrets[0])
    if iterations is None:
        iterations = optimal_iterations(n, len(secrets))

    qc = QuantumCircuit(n)
    qc.h(range(n))  # start in a uniform superposition over all 2**n guesses

    for _ in range(iterations):
        _mark_secrets(qc, secrets)
        _diffuser(qc, n)

    qc.measure_all()
    return qc


def crack(secret: SecretSpec, shots: int = 2048,
          iterations: int | None = None) -> Dict:
    """Run Grover's search for ``secret`` and report what came back.

    ``secret`` may be a single bit-string or several (a comma-separated string
    or a sequence) for a multi-solution search. Returns a dict with the
    recovered guess(es), whether the search matched every target, the combined
    success probability, the iteration count, and the full measurement
    histogram.
    """
    secrets = _normalize_secrets(secret)
    n = len(secrets[0])
    m = len(secrets)
    if iterations is None:
        iterations = optimal_iterations(n, m)

    qc = build_grover_circuit(secrets, iterations)
    simulator = AerSimulator()
    compiled = transpile(qc, simulator)
    result = simulator.run(compiled, shots=shots).result()
    raw_counts = result.get_counts()

    # Qiskit reports bit-strings little-endian (qubit n-1 leftmost), so reverse
    # each key to line it back up with our secret's left-to-right ordering.
    counts = {key[::-1]: value for key, value in raw_counts.items()}

    # The M most-sampled states are Grover's best guesses; a search succeeds when
    # that top-M set is exactly the set of marked secrets.
    ranked = sorted(counts, key=counts.get, reverse=True)
    top = ranked[:m]
    success = set(top) == set(secrets)
    # "Probability" here is the mass Grover piled onto the marked states — the
    # figure of merit for a multi-solution search, and identical to the single
    # state's probability when M == 1.
    probability = sum(counts.get(s, 0) for s in secrets) / shots
    return {
        "secret": secrets[0] if m == 1 else list(secrets),
        "secrets": list(secrets),
        "recovered": top[0] if m == 1 else top,
        "success": success,
        "probability": probability,
        "iterations": iterations,
        "search_space": 2 ** n,
        "counts": counts,
    }


def scan_iterations(secret: SecretSpec, shots: int = 2048,
                    max_iterations: int | None = None) -> List[Dict]:
    """Sweep Grover iteration counts and record the marked-state probability
    at each one.

    Grover amplitude isn't monotonic: it climbs toward a peak near the optimal
    iteration count, then *over-rotates* back down. Sweeping 0..K makes that
    sinusoidal behaviour visible, and confirms the ``round((pi/4)*sqrt(N/M))``
    sweet spot with an experiment rather than a formula. Returns one record per
    iteration count, each a subset of the :func:`crack` result plus its
    ``iterations`` value.
    """
    secrets = _normalize_secrets(secret)
    n = len(secrets[0])
    m = len(secrets)
    if max_iterations is None:
        # Go a bit past the optimum so the over-rotation dip is on display.
        max_iterations = max(2, 2 * optimal_iterations(n, m))

    records: List[Dict] = []
    for k in range(0, max_iterations + 1):
        outcome = crack(secrets, shots=shots, iterations=max(0, k))
        records.append({
            "iterations": k,
            "probability": outcome["probability"],
            "recovered": outcome["recovered"],
            "success": outcome["success"],
        })
    return records


def _pin_to_bits(pin: int, bits: int) -> str:
    if pin < 0 or pin >= 2 ** bits:
        raise SystemExit(f"PIN {pin} does not fit in {bits} bits (0..{2**bits - 1}).")
    return format(pin, f"0{bits}b")


def _parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Recover a secret bit-string with Grover's quantum search."
    )
    group = p.add_mutually_exclusive_group()
    group.add_argument("--secret",
                       help="secret bit-string, e.g. 1011; comma-separate "
                            "several (1011,0100) for a multi-solution search")
    group.add_argument("--pin", type=int, help="secret as an integer PIN (needs --bits)")
    p.add_argument("--bits", type=int, default=4,
                   help="bit-width when using --pin or a random secret (default: 4)")
    p.add_argument("--shots", type=int, default=2048, help="measurement shots (default: 2048)")
    p.add_argument("--iterations", type=int, default=None,
                   help="override Grover iterations (default: the optimal count)")
    p.add_argument("--scan", action="store_true",
                   help="sweep iteration counts and show how the success "
                        "probability climbs to a peak then over-rotates back down")
    p.add_argument("--plot", metavar="PATH", default=None,
                   help="save a PNG: the measurement histogram, or (with --scan) "
                        "the probability-vs-iterations curve")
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
        try:
            secrets = _normalize_secrets(args.secret)
        except ValueError as exc:
            raise SystemExit(f"--secret: {exc}.")
    elif args.pin is not None:
        secrets = [_pin_to_bits(args.pin, args.bits)]
    else:
        if args.seed is not None:
            random.seed(args.seed)
        secrets = ["".join(random.choice("01") for _ in range(args.bits))]
        print(f"(No secret given — rolled a random {args.bits}-bit one to crack.)")

    n = len(secrets[0])
    m = len(secrets)
    if n > 12:
        raise SystemExit(
            f"{n} qubits is a lot to simulate on a laptop; keep it <= 12 for a snappy demo."
        )
    if m >= 2 ** n:
        raise SystemExit(
            f"Can't mark {m} secrets in a {2**n}-state space — leave room for the search."
        )

    label = secrets[0] if m == 1 else ", ".join(secrets)
    plural = "secret" if m == 1 else f"{m} secrets"
    print(f"{plural.capitalize()} to crack : {label}  "
          f"(search space = 2^{n} = {2**n} possibilities)")
    classical_guesses = max(1, (2 ** n) // (m + 1))
    print(f"Classical brute force would need ~{classical_guesses} guesses on average.")

    if args.scan:
        _run_scan(secrets, args)
        return

    outcome = crack(secrets, shots=args.shots, iterations=args.iterations)

    print(f"Grover iterations: {outcome['iterations']} "
          f"(~sqrt(N/M), the quantum shortcut)")
    recovered = outcome["recovered"]
    print(f"Recovered guess  : {recovered if m == 1 else ', '.join(recovered)}")
    print(f"Success          : {'YES' if outcome['success'] else 'no'} "
          f"({outcome['probability'] * 100:.1f}% of shots landed on the target"
          f"{'' if m == 1 else 's'})")

    if args.plot:
        import matplotlib
        matplotlib.use("Agg")
        from qiskit.visualization import plot_histogram

        out_path = Path(args.plot)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig = plot_histogram(
            outcome["counts"],
            title=f"Grover search for secret {label}",
            sort="value_desc",
        )
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved histogram  -> {out_path}")


def _run_scan(secrets: Sequence[str], args: argparse.Namespace) -> None:
    """Sweep iteration counts, print a compact ASCII curve, and optionally plot.

    This surfaces Grover's over-rotation: the marked-state probability rises to
    a peak near the optimal iteration count and then falls again, so more
    iterations is *not* always better.
    """
    records = scan_iterations(secrets, shots=args.shots,
                              max_iterations=args.iterations)
    best = max(records, key=lambda r: r["probability"])
    print(f"Grover iteration sweep (0..{records[-1]['iterations']}, "
          f"peak at {best['iterations']}):")
    for rec in records:
        filled = int(round(rec["probability"] * 40))
        bar = "#" * filled + "-" * (40 - filled)
        marker = "  <- peak" if rec["iterations"] == best["iterations"] else ""
        print(f"  iter {rec['iterations']:>2} | {bar} | "
              f"{rec['probability'] * 100:5.1f}%{marker}")

    if args.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        out_path = Path(args.plot)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        xs = [r["iterations"] for r in records]
        ys = [r["probability"] * 100 for r in records]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.plot(xs, ys, marker="o", color="#6c3fc5")
        ax.axvline(best["iterations"], color="#c0392b", linestyle="--",
                   label=f"peak @ {best['iterations']}")
        ax.set_xlabel("Grover iterations")
        ax.set_ylabel("probability on marked state(s) (%)")
        ax.set_title(f"Grover amplitude sweep for {', '.join(secrets)}")
        ax.set_ylim(0, 100)
        ax.grid(True, alpha=0.3)
        ax.legend()
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved scan curve -> {out_path}")


if __name__ == "__main__":
    main()

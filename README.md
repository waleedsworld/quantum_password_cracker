# Quantum Password Cracker

> Grover's algorithm, off the whiteboard and into your terminal — watch a
> quantum search sniff out a secret in ~√N tries while a classical
> brute-forcer is still rolling up its sleeves.

<p align="center">
  <a href="#license"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-green.svg"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-blue.svg?logo=python&logoColor=white">
  <img alt="Qiskit 1.0+" src="https://img.shields.io/badge/Qiskit-1.0%2B-6929C4.svg?logo=qiskit&logoColor=white">
  <img alt="Backend: qiskit-aer" src="https://img.shields.io/badge/backend-qiskit--aer-blueviolet.svg">
  <img alt="Interface: CLI" src="https://img.shields.io/badge/interface-CLI-informational.svg">
  <img alt="Status: educational" src="https://img.shields.io/badge/status-educational-orange.svg">
</p>

<p align="center">
  <img src="assets/demo.gif" alt="Grover's search recovering a secret bit-string in the terminal" width="720">
  <br>
  <em>Grover's search converging on the secret — probability piling up on the right answer, run after run.</em>
</p>

This is a hands-on, runnable introduction to **quantum search**. It builds a
real Grover circuit that recovers a hidden bit-string (think: a tiny password
or PIN), runs it on a local simulator, and shows you the probabilities piling
up on the correct answer. There's also a gentle entanglement warm-up and an
optional path to real IBM Quantum hardware.

**A note on the name:** this cracks *toy* secrets — a handful of qubits on a
simulator. It will not touch your bank. What it *does* show, honestly, is the
shape of the quadratic speedup Grover's algorithm gives you, which is the
genuinely interesting (and genuinely important-for-cryptography) part.

![Quantum password cracker running in the terminal](assets/cli_demo.png)

---

## Features

- **Real Grover circuit, not pseudocode** — superposition, a phase oracle, and
  the diffusion operator, all assembled with Qiskit and run on `qiskit-aer`.
- **Crack a secret three ways** — an explicit bit-string (`--secret`), an
  integer PIN (`--pin`), or a freshly randomized target (`--bits`).
- **Optimal iteration count, automatically** — the CLI picks the
  `round((π/4)·√N)` sweet spot, or you can override it with `--iterations`.
- **See the speedup** — the run reports the quantum iteration count next to the
  classical `N/2` guesses so the quadratic gap is right there on screen.
- **Publication-ready histograms** — drop `--plot PATH` to save the measurement
  distribution as a PNG.
- **Reproducible demos** — `--seed` pins the random secret for repeatable runs.
- **An entanglement warm-up** — a 2-qubit Bell state to build intuition before
  the main event.
- **A path to real hardware** — an optional script to run on IBM Quantum.

---

## Why this is cool

A classical attacker with no hints has to try passwords one by one. For a
search space of `N` possibilities, that's about `N/2` guesses on average.

Grover's algorithm flips the amplitude of the correct answer and then
amplifies it, converging on the secret in about **`√N`** steps. Quadratic
speedup, no hints required. For a 10-bit secret that's ~32 quantum iterations
versus ~512 classical guesses — and the gap only widens.

This repo lets you *watch* that happen.

---

## Quickstart

```bash
git clone https://github.com/waleedsworld/quantum_password_cracker.git
cd quantum_password_cracker
python -m venv env && source env/bin/activate     # Windows: env\Scripts\activate
pip install -r requirements.txt

python grover_cracker.py --secret 1011
```

You'll see something like:

```
Secret to crack : 1011  (search space = 2^4 = 16 possibilities)
Classical brute force would need ~8 guesses on average.
Grover iterations: 3 (~sqrt(N), the quantum shortcut)
Recovered guess  : 1011
Success          : YES (96.6% of shots landed on it)
```

Full prerequisites and an IBM-hardware path are in [INSTALL.md](./INSTALL.md).

---

## Usage

The star of the show is **`grover_cracker.py`**:

```bash
# Crack an explicit secret bit-string
python grover_cracker.py --secret 101101

# Crack a random n-bit secret (great for demos)
python grover_cracker.py --bits 5

# Crack a numeric PIN, encoded to bits for you
python grover_cracker.py --pin 13 --bits 5

# Crack several secrets at once — the multi-solution oracle marks them all
python grover_cracker.py --secret 1011,0100

# Watch the amplitude climb to a peak and over-rotate back down
python grover_cracker.py --secret 1011 --scan

# Save the measurement histogram as a PNG
python grover_cracker.py --secret 1011 --plot docs/media/grover_4bit.png

# Reproducible random secret
python grover_cracker.py --bits 4 --seed 42
```

| Flag           | What it does                                              |
| -------------- | -------------------------------------------------------- |
| `--secret S`   | Secret bit-string(s); comma-separate for multi-solution  |
| `--pin N`      | Secret as an integer PIN (pair with `--bits`)            |
| `--bits N`     | Bit-width for `--pin` or a random secret (default `4`)   |
| `--shots N`    | Number of measurement shots (default `2048`)             |
| `--iterations` | Override the Grover iteration count (default: optimal)   |
| `--scan`       | Sweep iteration counts and chart the probability curve   |
| `--plot PATH`  | Save a PNG (histogram, or the curve when paired with `--scan`) |
| `--seed N`     | Seed the random secret for reproducibility               |

### Cracking more than one secret

Real search spaces often hide several valid answers. Comma-separate them and the
oracle phase-marks every target, while the iteration count auto-tunes to the
`round((π/4)·√(N/M))` sweet spot for `M` marked items:

```bash
python grover_cracker.py --secret 1011,0100
```

Both secrets come back among the top measured states, and the reported
probability is the mass Grover piled onto the marked set.

### Watching Grover over-rotate

Grover amplitude is periodic: it rises to a peak near the optimal iteration
count, then *falls again* if you keep going — so more iterations is not always
better. `--scan` makes that visible:

```bash
python grover_cracker.py --secret 1011 --scan
```

```
Grover iteration sweep (0..6, peak at 3):
  iter  0 | ##-------------------------------------- |   6.2%
  iter  1 | ###################--------------------- |  47.5%
  iter  2 | ####################################---- |  91.1%
  iter  3 | ######################################-- |  96.1%  <- peak
  iter  4 | ######################------------------ |  56.2%
  iter  5 | #####----------------------------------- |  11.9%
  iter  6 | ---------------------------------------- |   1.1%
```

Add `--plot scan.png` to save the same curve as a chart.

Keep secrets to **≤ 12 bits** — beyond that the simulator has to juggle a lot
of amplitudes on your laptop.

### Interactive terminal UI

Prefer knobs and dials to flags? There's a full-screen TUI built on
[Textual](https://textual.textualize.io/):

```bash
pip install -r requirements-tui.txt   # core deps + textual
python grover_tui.py                  # or: python grover_cracker.py --tui
```

Pick a mode (explicit bit-string, numeric PIN, or a rolled random secret), set
the shots and iteration count, and press **Crack it** (or the `r` key). The
Grover circuit runs on a background thread so the interface stays responsive,
then paints a live text histogram — the winning state starred — alongside the
recovered guess, confidence, and how many fewer steps Grover took versus a
classical brute-forcer. Textual is an optional extra; the core CLI never
imports it.

### The entanglement warm-up

```bash
python demo/demo_circuit.py
```

Prepares a 2-qubit Bell state and shows the tell-tale ~50/50 split between
`00` and `11` — correlated outcomes, i.e. entanglement. Saves a histogram to
`demo/output/bell_state.png`.

---

## Architecture

Three moving parts, all in `grover_cracker.py`, wrapped in an argparse CLI:

1. **Superposition.** A layer of Hadamard gates puts the register into a
   uniform superposition over all `2^n` candidate passwords at once.
2. **The oracle (`_mark_secret`).** A phase oracle flips the sign of *just*
   the secret's amplitude. We wrap a multi-controlled-Z in `X` gates on the
   qubits where the secret bit is `0`, so the controls all read `1` for exactly
   the target state.
3. **The diffuser (`_diffuser`).** Grover's diffusion operator reflects every
   amplitude about their mean, nudging probability toward the marked state.

Repeat steps 2–3 about `round((π/4)·√N)` times — the sweet spot where the
correct answer's probability peaks — then measure on the `qiskit-aer` simulator.

```
|0…0> ──[H]──┬─(oracle)─(diffuser)─┬─ … ─── measure
             └──── repeat √N times ┘
```

Data flow, end to end:

```
CLI args ──► secret encoding ──► build Grover circuit ──► qiskit-aer run
 (argparse)   (bits / pin)        (oracle + diffuser)      (shots)
                                                              │
              recovered guess ◄── argmax of counts ◄── measurement histogram
                                                              │
                                                     optional PNG (--plot)
```

---

## Screenshots

**Grover search recovering the secret `1011`** — nearly all the probability
mass (1978 of 2048 shots) lands on the right answer:

![Grover histogram](docs/media/grover_4bit.png)

**Bell-state warm-up** — entanglement's 50/50 correlation:

![Bell state histogram](docs/media/bell_state.png)

---

## Project layout

```
quantum_password_cracker/
├── grover_cracker.py       # ⭐ the Grover search CLI (main attraction)
├── grover_tui.py           # interactive Textual terminal UI (--tui)
├── requirements.txt        # pinned dependencies
├── requirements-tui.txt    # core deps + textual (for the TUI)
├── INSTALL.md              # step-by-step setup
├── assets/                 # README demo media (demo.gif)
├── demo/
│   ├── demo_circuit.py     # Bell-state entanglement warm-up
│   └── run_on_ibm.py       # optional: run on real IBM Quantum hardware
├── research/
│   └── software_details.md # frameworks + algorithms notes
└── docs/media/             # histograms used in this README
```

---

## Research notes

The [`research/`](./research/software_details.md) folder collects background on
the quantum ecosystem:

- **Frameworks:** Qiskit (IBM), Cirq (Google), PyQuil (Rigetti), ProjectQ.
- **Algorithms:** Grover's search (`O(√N)`) and Shor's factoring
  (`O((log N)³)`), plus their cryptographic implications.

---

## Requirements

- Python 3.9+
- [Qiskit](https://www.ibm.com/quantum/qiskit) 1.0+ and `qiskit-aer`
- `matplotlib` for the histograms
- *(optional)* `qiskit-ibm-runtime` to run on real hardware

---

## Live demo

Live demo — deploying soon.

---

## Testing

An automated `pytest` suite lives under [`tests/`](./tests) and covers the pure
helpers (iteration count, PIN encoding), the Grover circuit construction, the
full crack-on-simulator path, and the argparse CLI.

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest
```

The simulator-backed tests deliberately assert strict secret recovery only for
search spaces of eight states or more (`n >= 3`), where Grover's amplitude
amplification reliably dominates; the smaller widths are exercised through the
probability and structure checks instead.

---

## Contributing

PRs welcome — see [CONTRIBUTING.md](./CONTRIBUTING.md). Good first issues:
a classical-vs-quantum benchmark chart, wiring the Grover circuit to real IBM
hardware, or an oracle that reads its target from a hashed password.

## License

MIT — see [LICENSE](./LICENSE).

## Contact

Waleed Ajmal · info@techrealm.pk

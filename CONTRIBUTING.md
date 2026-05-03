# Contributing

Thanks for taking an interest — quantum-curious folks are always welcome here.

## Ground rules
- Be kind, be curious. This is a learning project first.
- Keep changes focused; one idea per pull request.
- No real cryptographic attacks. This repo is a teaching model that runs on a
  simulator; please keep it that way.

## Getting set up
```bash
git clone https://github.com/waleedsworld/quantum_password_cracker.git
cd quantum_password_cracker
python -m venv env && source env/bin/activate
pip install -r requirements.txt
```

## Before you open a PR
- Run the demos so you know they still work:
  ```bash
  python demo/demo_circuit.py
  python grover_cracker.py --secret 1011
  ```
- Explain *why* in the PR description, not just *what*.
- If you add a script, add a short note about it to the README.

## Ideas that would be genuinely useful
- A multi-solution oracle (crack one of several valid passwords).
- A classical-vs-quantum guess-count benchmark chart.
- Support for running the Grover circuit on real IBM hardware.

Happy hacking — may your amplitudes always interfere constructively.

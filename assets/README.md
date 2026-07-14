# assets/

Media referenced by the top-level [README](../README.md).

## demo.gif

`demo.gif` is the hero animation shown at the top of the README — a short
screen capture of a Grover run recovering a secret in the terminal.

To (re)record it, run a live crack and capture the terminal, e.g. with
[`asciinema`](https://asciinema.org/) + [`agg`](https://github.com/asciinema/agg):

```bash
asciinema rec demo.cast -c "python grover_cracker.py --bits 5 --seed 42"
agg demo.cast assets/demo.gif
```

Keep it short (a few seconds) and under ~2 MB so the README stays quick to load.

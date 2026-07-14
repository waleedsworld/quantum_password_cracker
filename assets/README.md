# assets/

Media referenced by the top-level [README](../README.md).

## cli_demo.png

`cli_demo.png` is the hero image shown at the top of the README — a screen
capture of a Grover run recovering a secret in the terminal.

To (re)record a fresh capture, run a live crack and screenshot the terminal, or
capture an animation with
[`asciinema`](https://asciinema.org/) + [`agg`](https://github.com/asciinema/agg):

```bash
asciinema rec demo.cast -c "python grover_cracker.py --bits 5 --seed 42"
agg demo.cast assets/cli_demo.gif
```

Keep it short (a few seconds) and small so the README stays quick to load.

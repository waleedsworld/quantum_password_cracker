"""Interactive terminal UI for the Quantum Password Cracker.

A Textual-powered front end for ``grover_cracker``: type a secret (or a PIN,
or just a bit-width for a random one), press *Crack*, and watch the Grover
search amplify the probability of the right answer in a live text histogram —
no PNG viewer required.

Launch it either way:

    python grover_tui.py
    python grover_cracker.py --tui

Textual is an optional extra; install it with ``pip install textual`` (or
``pip install -r requirements-tui.txt``). The core CLI never imports it.
"""

from __future__ import annotations

import random
from typing import Dict

try:
    from textual.app import App, ComposeResult
    from textual.containers import Horizontal, Vertical, VerticalScroll
    from textual.reactive import reactive
    from textual.widgets import (
        Button,
        Footer,
        Header,
        Input,
        Label,
        RadioButton,
        RadioSet,
        Static,
    )
    from textual.worker import Worker, WorkerState
except ModuleNotFoundError as exc:  # pragma: no cover - guidance path
    raise SystemExit(
        "The TUI needs Textual. Install it with:\n"
        "    pip install textual\n"
        "or:\n"
        "    pip install -r requirements-tui.txt"
    ) from exc

from grover_cracker import crack, optimal_iterations

MAX_BITS = 12


def _histogram_text(counts: Dict[str, int], secret: str, width: int = 32,
                    top: int = 12) -> str:
    """Render a measurement histogram as aligned Unicode bars.

    The row matching ``secret`` is starred so the eye lands on the winner.
    """
    if not counts:
        return "(no results yet)"
    total = sum(counts.values()) or 1
    ordered = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:top]
    peak = ordered[0][1] or 1
    key_w = max(len(k) for k, _ in ordered)

    lines = []
    for state, shots in ordered:
        bar = "█" * max(1, round(width * shots / peak))
        pct = 100.0 * shots / total
        mark = "★" if state == secret else " "
        lines.append(f"{mark} {state:>{key_w}} {bar:<{width}} {pct:5.1f}%  ({shots})")
    return "\n".join(lines)


class ResultPanel(Static):
    """Scrollable panel that shows the summary + live histogram."""

    def show_running(self, secret: str, iterations: int, search_space: int) -> None:
        classical = search_space // 2 or 1
        self.update(
            f"[b]Secret[/b]        {secret}\n"
            f"[b]Search space[/b]  2^{len(secret)} = {search_space}\n"
            f"[b]Classical[/b]     ~{classical} guesses on average\n"
            f"[b]Grover iters[/b]  {iterations}  (~√N shortcut)\n\n"
            "[yellow]Running the Grover circuit on the simulator…[/yellow]"
        )

    def show_result(self, outcome: Dict) -> None:
        classical = outcome["search_space"] // 2 or 1
        status = (
            "[b green]SUCCESS[/b green]" if outcome["success"]
            else "[b red]missed[/b red]"
        )
        speedup = classical / max(1, outcome["iterations"])
        hist = _histogram_text(outcome["counts"], outcome["secret"])
        self.update(
            f"[b]Secret[/b]        {outcome['secret']}\n"
            f"[b]Recovered[/b]     {outcome['recovered']}   {status}\n"
            f"[b]Confidence[/b]    {outcome['probability'] * 100:.1f}% of shots\n"
            f"[b]Search space[/b]  2^{len(outcome['secret'])} = {outcome['search_space']}\n"
            f"[b]Grover iters[/b]  {outcome['iterations']}   "
            f"(classical ~{classical}, ≈{speedup:.0f}× fewer)\n\n"
            f"[b]Measurement histogram[/b]\n{hist}"
        )

    def show_error(self, message: str) -> None:
        self.update(f"[b red]Error[/b red]\n{message}")


class GroverTUI(App):
    """A small dashboard around Grover's quantum search."""

    TITLE = "Quantum Password Cracker"
    SUB_TITLE = "Grover's search, live in your terminal"

    CSS = """
    Screen { layout: vertical; }
    #controls {
        height: auto;
        padding: 1 2;
        border: round $accent;
    }
    #controls Input { width: 22; }
    .field { height: auto; margin: 0 2 0 0; }
    .field Label { color: $text-muted; }
    RadioSet { height: auto; border: none; }
    #run-row { height: auto; padding: 1 0 0 0; }
    #status-line { color: $text-muted; padding: 0 2; height: 1; }
    #result {
        height: 1fr;
        padding: 1 2;
        border: round $secondary;
    }
    """

    BINDINGS = [
        ("r", "crack", "Crack"),
        ("g", "randomize", "Random secret"),
        ("q", "quit", "Quit"),
    ]

    busy: reactive[bool] = reactive(False)

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Vertical(id="controls"):
            with RadioSet(id="mode"):
                yield RadioButton("Explicit bit-string", value=True, id="mode-bits-str")
                yield RadioButton("Numeric PIN", id="mode-pin")
                yield RadioButton("Random secret", id="mode-random")
            with Horizontal():
                with Vertical(classes="field"):
                    yield Label("Secret / PIN")
                    yield Input(value="1011", id="secret", placeholder="e.g. 1011")
                with Vertical(classes="field"):
                    yield Label("Bits (PIN/random)")
                    yield Input(value="4", id="bits", type="integer")
                with Vertical(classes="field"):
                    yield Label("Shots")
                    yield Input(value="2048", id="shots", type="integer")
                with Vertical(classes="field"):
                    yield Label("Iterations (blank=auto)")
                    yield Input(value="", id="iterations", placeholder="auto")
            with Horizontal(id="run-row"):
                yield Button("Crack it  ▶", id="crack", variant="success")
                yield Button("Roll random", id="randomize", variant="primary")
        yield Static("", id="status-line")
        with VerticalScroll(id="result"):
            yield ResultPanel(
                "Pick a mode, set a secret, and press [b]Crack it[/b] "
                "(or the [b]r[/b] key).",
                id="result-panel",
            )
        yield Footer()

    # -- helpers ---------------------------------------------------------

    @property
    def _panel(self) -> ResultPanel:
        return self.query_one("#result-panel", ResultPanel)

    def _status(self, text: str) -> None:
        self.query_one("#status-line", Static).update(text)

    def _selected_mode(self) -> str:
        rs = self.query_one("#mode", RadioSet)
        pressed = rs.pressed_button
        return pressed.id if pressed else "mode-bits-str"

    def _resolve_secret(self) -> str:
        """Turn the current form state into a validated secret bit-string."""
        mode = self._selected_mode()
        bits_raw = self.query_one("#bits", Input).value.strip()
        try:
            bits = int(bits_raw) if bits_raw else 4
        except ValueError as exc:
            raise ValueError("Bits must be a whole number.") from exc
        if bits < 1 or bits > MAX_BITS:
            raise ValueError(f"Keep bits between 1 and {MAX_BITS}.")

        if mode == "mode-pin":
            pin_raw = self.query_one("#secret", Input).value.strip()
            try:
                pin = int(pin_raw)
            except ValueError as exc:
                raise ValueError("PIN must be an integer.") from exc
            if pin < 0 or pin >= 2 ** bits:
                raise ValueError(f"PIN must fit in {bits} bits (0..{2 ** bits - 1}).")
            return format(pin, f"0{bits}b")

        if mode == "mode-random":
            return "".join(random.choice("01") for _ in range(bits))

        secret = self.query_one("#secret", Input).value.strip()
        if not secret or any(c not in "01" for c in secret):
            raise ValueError("Secret must be a non-empty string of 0s and 1s.")
        if len(secret) > MAX_BITS:
            raise ValueError(f"Secret too long; keep it ≤ {MAX_BITS} bits.")
        return secret

    def _read_shots_iters(self):
        shots_raw = self.query_one("#shots", Input).value.strip()
        iters_raw = self.query_one("#iterations", Input).value.strip()
        shots = int(shots_raw) if shots_raw else 2048
        if shots < 1:
            raise ValueError("Shots must be a positive integer.")
        iterations = int(iters_raw) if iters_raw else None
        if iterations is not None and iterations < 1:
            raise ValueError("Iterations must be a positive integer (or blank).")
        return shots, iterations

    # -- actions ---------------------------------------------------------

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "crack":
            self.action_crack()
        elif event.button.id == "randomize":
            self.action_randomize()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.action_crack()

    def action_randomize(self) -> None:
        bits_raw = self.query_one("#bits", Input).value.strip()
        try:
            bits = int(bits_raw) if bits_raw else 4
        except ValueError:
            bits = 4
        bits = max(1, min(MAX_BITS, bits))
        secret = "".join(random.choice("01") for _ in range(bits))
        # Flip to explicit mode so the rolled secret is visible + reproducible.
        self.query_one("#mode", RadioSet).query_one("#mode-bits-str", RadioButton).value = True
        self.query_one("#secret", Input).value = secret
        self._status(f"Rolled a random {bits}-bit secret: {secret}")

    def action_crack(self) -> None:
        if self.busy:
            self._status("Already running — hold on…")
            return
        try:
            secret = self._resolve_secret()
            shots, iterations = self._read_shots_iters()
        except ValueError as exc:
            self._panel.show_error(str(exc))
            self._status("Fix the inputs and try again.")
            return

        iters = iterations if iterations is not None else optimal_iterations(len(secret))
        self.busy = True
        self.query_one("#crack", Button).disabled = True
        self._status("Building and simulating the Grover circuit…")
        self._panel.show_running(secret, iters, 2 ** len(secret))
        self.run_worker(
            lambda: crack(secret, shots=shots, iterations=iterations),
            name="grover",
            thread=True,
        )

    def on_worker_state_changed(self, event: Worker.StateChanged) -> None:
        if event.worker.name != "grover":
            return
        if event.state is WorkerState.SUCCESS:
            outcome = event.worker.result
            self._panel.show_result(outcome)
            verdict = "recovered it" if outcome["success"] else "did not land on it"
            self._status(
                f"Done — Grover {verdict} "
                f"({outcome['probability'] * 100:.1f}% confidence)."
            )
            self.busy = False
            self.query_one("#crack", Button).disabled = False
        elif event.state is WorkerState.ERROR:
            self._panel.show_error(str(event.worker.error))
            self._status("The simulation failed — see the panel.")
            self.busy = False
            self.query_one("#crack", Button).disabled = False


def run() -> None:
    """Entry point used by ``python grover_tui.py`` and ``--tui``."""
    GroverTUI().run()


if __name__ == "__main__":
    run()

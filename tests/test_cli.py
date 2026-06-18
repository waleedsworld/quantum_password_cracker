"""Tests for the argparse CLI layer: argument parsing and ``main`` behaviour."""

import pytest

import grover_cracker as gc


class TestParseArgs:
    def test_defaults(self):
        args = gc._parse_args([])
        assert args.bits == 4
        assert args.shots == 2048
        assert args.iterations is None
        assert args.plot is None
        assert args.secret is None
        assert args.pin is None

    def test_secret_argument(self):
        args = gc._parse_args(["--secret", "1010"])
        assert args.secret == "1010"

    def test_pin_and_bits(self):
        args = gc._parse_args(["--pin", "13", "--bits", "5"])
        assert args.pin == 13
        assert args.bits == 5

    def test_secret_and_pin_are_mutually_exclusive(self):
        with pytest.raises(SystemExit):
            gc._parse_args(["--secret", "10", "--pin", "3"])


class TestMain:
    def test_explicit_secret_reports_success(self, capsys):
        gc.main(["--secret", "101", "--shots", "512"])
        out = capsys.readouterr().out
        assert "101" in out
        assert "YES" in out

    def test_pin_is_encoded(self, capsys):
        gc.main(["--pin", "5", "--bits", "3", "--shots", "512"])
        out = capsys.readouterr().out
        assert "101" in out  # 5 in 3 bits

    def test_random_secret_with_seed_is_deterministic(self, capsys):
        gc.main(["--bits", "3", "--seed", "7", "--shots", "256"])
        first = capsys.readouterr().out
        gc.main(["--bits", "3", "--seed", "7", "--shots", "256"])
        second = capsys.readouterr().out
        secret_line = lambda text: next(
            line for line in text.splitlines() if line.startswith("Secret to crack")
        )
        assert secret_line(first) == secret_line(second)

    def test_invalid_secret_characters_exit(self):
        with pytest.raises(SystemExit):
            gc.main(["--secret", "10x1"])

    def test_empty_secret_exits(self):
        with pytest.raises(SystemExit):
            gc.main(["--secret", ""])

    def test_too_many_qubits_exit(self):
        with pytest.raises(SystemExit):
            gc.main(["--secret", "1" * 13])

    def test_plot_writes_file(self, tmp_path, capsys):
        out_file = tmp_path / "hist.png"
        gc.main(["--secret", "10", "--shots", "256", "--plot", str(out_file)])
        assert out_file.exists()
        assert out_file.stat().st_size > 0

"""Unit tests for the pure, non-quantum helpers in :mod:`grover_cracker`.

These run instantly — no simulator involved — and pin down the arithmetic and
input-validation behaviour that the CLI and the quantum core both rely on.
"""

import math

import pytest

import grover_cracker as gc


class TestOptimalIterations:
    def test_matches_pi_over_four_sqrt_n_formula(self):
        for n in range(1, 9):
            expected = max(1, round((math.pi / 4) * math.sqrt(2 ** n)))
            assert gc.optimal_iterations(n) == expected

    def test_never_returns_zero(self):
        # Even for a single qubit (N = 2) the count must be at least one, else
        # Grover would perform no amplification at all.
        assert gc.optimal_iterations(1) >= 1

    def test_is_monotonic_non_decreasing(self):
        counts = [gc.optimal_iterations(n) for n in range(1, 11)]
        assert counts == sorted(counts)

    def test_known_values(self):
        # sqrt(16) = 4, pi/4 * 4 = 3.14 -> rounds to 3.
        assert gc.optimal_iterations(4) == 3
        # sqrt(4) = 2, pi/4 * 2 = 1.57 -> rounds to 2.
        assert gc.optimal_iterations(2) == 2


class TestPinToBits:
    def test_zero_padding(self):
        assert gc._pin_to_bits(5, 4) == "0101"
        assert gc._pin_to_bits(0, 3) == "000"

    def test_max_value_fits(self):
        assert gc._pin_to_bits(7, 3) == "111"

    def test_width_is_respected(self):
        assert len(gc._pin_to_bits(1, 8)) == 8

    def test_out_of_range_raises(self):
        with pytest.raises(SystemExit):
            gc._pin_to_bits(8, 3)  # 8 does not fit in 3 bits (0..7)

    def test_negative_raises(self):
        with pytest.raises(SystemExit):
            gc._pin_to_bits(-1, 4)

    def test_roundtrip_with_int(self):
        for value in range(0, 16):
            bits = gc._pin_to_bits(value, 4)
            assert int(bits, 2) == value

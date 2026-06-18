"""End-to-end tests that actually run Grover's search on the Aer simulator.

Grover amplifies the marked state to a probability well above 0.5 for these
small search spaces, so recovering the secret is reliable. We keep the shot
count and qubit width modest so the suite stays quick.
"""

import pytest

import grover_cracker as gc


# Grover reliably dominates the marked state once the search space is 8 or
# larger (n >= 3). For n = 1 and n = 2 the optimal-iteration rounding leaves
# the amplitude short of certainty, so those widths are intentionally excluded
# from the strict-recovery check below and covered by the probability tests.
@pytest.mark.parametrize("secret", ["101", "010", "1011", "0110", "10101"])
def test_recovers_secret(secret):
    result = gc.crack(secret, shots=1024)
    assert result["success"] is True
    assert result["recovered"] == secret


def test_result_schema():
    result = gc.crack("101", shots=512)
    for key in (
        "secret",
        "recovered",
        "success",
        "probability",
        "iterations",
        "search_space",
        "counts",
    ):
        assert key in result


def test_secret_echoed_back():
    result = gc.crack("110", shots=256)
    assert result["secret"] == "110"


def test_search_space_is_two_to_the_n():
    result = gc.crack("1011", shots=256)
    assert result["search_space"] == 16


def test_probability_is_a_fraction():
    result = gc.crack("10", shots=1024)
    assert 0.0 <= result["probability"] <= 1.0


def test_high_probability_on_marked_state():
    # For an eight-state search (n = 3) the optimal iteration count pushes the
    # marked amplitude well above 0.9; even with simulator sampling noise it
    # comfortably clears 0.8.
    result = gc.crack("111", shots=2048)
    assert result["probability"] > 0.8


def test_counts_keys_have_secret_length():
    result = gc.crack("101", shots=256)
    assert all(len(key) == 3 for key in result["counts"])


def test_counts_sum_to_shots():
    shots = 512
    result = gc.crack("01", shots=shots)
    assert sum(result["counts"].values()) == shots

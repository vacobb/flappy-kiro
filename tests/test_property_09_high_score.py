import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from hypothesis import given, settings, strategies as st

from game_logic import update_high_score

scores = st.integers(min_value=0, max_value=10**9)


# Feature: flappy-kiro, Property 9: High score only increases, never decreases
# **Validates: Requirements 4.2**
@settings(max_examples=100)
@given(current=scores, final=scores)
def test_high_score_never_decreases(current, final):
    updated = update_high_score(current, final)
    assert updated >= current
    if final > current:
        assert updated == final
    else:
        assert updated == current


# Feature: flappy-kiro, Property 9: High score only increases, never decreases
# **Validates: Requirements 4.2**
@settings(max_examples=100)
@given(current=scores, runs=st.lists(scores, max_size=30))
def test_high_score_monotonic_over_runs(current, runs):
    high = current
    for final in runs:
        new_high = update_high_score(high, final)
        assert new_high >= high
        high = new_high
    assert high == max([current] + runs)

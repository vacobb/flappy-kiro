import os
import sys

from hypothesis import given, strategies as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from game_logic import (  # noqa: E402
    DIFFICULTY_SCORE_INTERVAL,
    MIN_GAP_SIZE,
    gap_size_for_score,
)

scores = st.integers(min_value=0, max_value=10_000)


# Feature: flappy-kiro, Property 6: Gap size is non-increasing in score and floored
# **Validates: Requirements 2.5**
@given(a=scores, b=scores)
def test_gap_non_increasing_and_floored(a, b):
    s1, s2 = min(a, b), max(a, b)
    assert gap_size_for_score(s1) >= gap_size_for_score(s2) >= MIN_GAP_SIZE


# Feature: flappy-kiro, Property 6: Gap size is non-increasing in score and floored
# **Validates: Requirements 2.5**
@given(k=st.integers(min_value=1, max_value=1_000))
def test_gap_strictly_decreases_at_each_interval_above_floor(k):
    score = k * DIFFICULTY_SCORE_INTERVAL
    before = gap_size_for_score(score - 1)
    if before > MIN_GAP_SIZE:
        assert gap_size_for_score(score) < before
    else:
        assert gap_size_for_score(score) == MIN_GAP_SIZE

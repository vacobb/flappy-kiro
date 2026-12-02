import os
import sys

from hypothesis import given, settings, strategies as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
import game_logic as gl  # noqa: E402


# Feature: flappy-kiro, Property 5: Scroll speed is non-decreasing in score and capped
# **Validates: Requirements 2.4**
@settings(max_examples=100)
@given(
    s1=st.integers(min_value=0, max_value=10_000),
    delta=st.integers(min_value=0, max_value=10_000),
)
def test_scroll_speed_non_decreasing_and_capped(s1, delta):
    s2 = s1 + delta
    v1 = gl.scroll_speed_for_score(s1)
    v2 = gl.scroll_speed_for_score(s2)
    assert v1 <= v2 <= gl.MAX_SCROLL_SPEED
    assert v1 >= gl.BASE_SCROLL_SPEED


# Feature: flappy-kiro, Property 5: Scroll speed is non-decreasing in score and capped
# **Validates: Requirements 2.4**
@settings(max_examples=100)
@given(level=st.integers(min_value=1, max_value=1_000))
def test_scroll_speed_increases_at_each_interval_below_cap(level):
    score = level * gl.DIFFICULTY_SCORE_INTERVAL
    before = gl.scroll_speed_for_score(score - 1)
    after = gl.scroll_speed_for_score(score)
    if before < gl.MAX_SCROLL_SPEED:
        assert after > before
    else:
        assert after == before == gl.MAX_SCROLL_SPEED

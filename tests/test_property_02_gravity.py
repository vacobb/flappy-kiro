import os
import sys

import pytest
from hypothesis import given, settings, strategies as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

import game_logic as gl  # noqa: E402


# Feature: flappy-kiro, Property 2: Gravity increases downward velocity up to the cap
# **Validates: Requirements 1.2**
@settings(max_examples=100)
@given(
    x=st.floats(-1000, 1000),
    y=st.floats(-1000, 2000),
    # Include values below, around, and above the fall-speed cap.
    velocity=st.floats(-50, 50),
    score=st.integers(min_value=0, max_value=200),
)
def test_gravity_increases_velocity_up_to_cap(x, y, velocity, score):
    state = gl.GameState(
        bird=gl.Bird(x=x, y=y, velocity_y=velocity),
        walls=[],
        score=score,
        running=True,
    )

    result = gl.step(state)

    expected_velocity = min(velocity + gl.GRAVITY, gl.MAX_FALL_SPEED)
    assert result.bird.velocity_y == pytest.approx(expected_velocity)
    assert result.bird.velocity_y <= gl.MAX_FALL_SPEED
    if velocity + gl.GRAVITY <= gl.MAX_FALL_SPEED:
        assert result.bird.velocity_y == pytest.approx(velocity + gl.GRAVITY)
    else:
        assert result.bird.velocity_y == gl.MAX_FALL_SPEED
    assert result.bird.y == pytest.approx(y + result.bird.velocity_y)

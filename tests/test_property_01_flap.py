import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from hypothesis import given, settings, strategies as st

from game_logic import FLAP_VELOCITY, Bird, GameState, WallPair, flap


@st.composite
def running_states(draw):
    """Running states: fresh game, optionally advanced, with arbitrary bird position/velocity."""
    gap_top = draw(st.floats(60, 350, allow_nan=False, allow_infinity=False))
    walls = [WallPair(x=draw(st.floats(-60, 480)), gap_top=gap_top, gap_size=170)]
    score = draw(st.integers(0, 100))
    y = draw(st.floats(-1000, 2000, allow_nan=False, allow_infinity=False))
    vy = draw(st.floats(-100, 100, allow_nan=False, allow_infinity=False))
    x = draw(st.floats(0, 480, allow_nan=False, allow_infinity=False))
    return GameState(bird=Bird(x=x, y=y, velocity_y=vy), walls=walls, score=score, running=True)


# Feature: flappy-kiro, Property 1: Flap sets upward velocity
# **Validates: Requirements 1.1**
@settings(max_examples=100)
@given(running_states())
def test_flap_sets_upward_velocity(state):
    before_y = state.bird.y
    result = flap(state)
    assert result.bird.velocity_y == FLAP_VELOCITY
    assert result.bird.velocity_y < 0
    assert result.bird.y == before_y

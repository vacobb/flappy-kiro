import math
import os
import random
import sys

from hypothesis import given, settings, strategies as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from game_logic import (  # noqa: E402
    Bird,
    GameState,
    WallPair,
    BIRD_RADIUS,
    CEILING_Y,
    GROUND_Y,
    SCREEN_WIDTH,
    WALL_WIDTH,
    check_collision,
    flap,
    new_game,
    step,
)


def _circle_overlaps_rect(cx, cy, r, left, top, right, bottom):
    """Independent oracle (case analysis, not the clamp trick used by the code)."""
    if left <= cx <= right:
        return cy - r < bottom and cy + r > top
    if top <= cy <= bottom:
        return (left - cx < r) if cx < left else (cx - right < r)
    corner_x = left if cx < left else right
    corner_y = top if cy < top else bottom
    return math.hypot(cx - corner_x, cy - corner_y) < r


def expected_collision(state):
    b = state.bird
    r = BIRD_RADIUS
    if b.y + r >= GROUND_Y or b.y - r <= CEILING_Y:
        return True
    for w in state.walls:
        left, right = w.x, w.x + WALL_WIDTH
        if _circle_overlaps_rect(b.x, b.y, r, left, CEILING_Y, right, w.gap_top):
            return True
        if _circle_overlaps_rect(b.x, b.y, r, left, w.gap_top + w.gap_size, right, GROUND_Y):
            return True
    return False


@st.composite
def wall_pairs(draw):
    gap = draw(st.floats(min_value=90, max_value=170))
    gap_top = draw(st.floats(min_value=0, max_value=GROUND_Y - gap))
    x = draw(st.floats(min_value=-WALL_WIDTH, max_value=SCREEN_WIDTH))
    return WallPair(x=x, gap_top=gap_top, gap_size=gap)


@st.composite
def arbitrary_states(draw):
    """Bird anywhere (including out of bounds) with random walls near the bird."""
    bird_x = draw(st.floats(min_value=0, max_value=SCREEN_WIDTH))
    bird_y = draw(st.floats(min_value=-50, max_value=GROUND_Y + 50))
    vel = draw(st.floats(min_value=-7, max_value=10))
    walls = draw(st.lists(wall_pairs(), min_size=0, max_size=3))
    # Bias some walls to overlap the bird horizontally so wall hits are exercised.
    if walls and draw(st.booleans()):
        walls[0].x = bird_x - draw(st.floats(min_value=-30, max_value=WALL_WIDTH + 30))
    return GameState(bird=Bird(x=bird_x, y=bird_y, velocity_y=vel), walls=walls, running=True)


# Feature: flappy-kiro, Property 8: Collision ends the run, and only collision ends the run
# **Validates: Requirements 3.1**
@settings(max_examples=300)
@given(state=arbitrary_states())
def test_check_collision_iff_overlap(state):
    assert check_collision(state) == expected_collision(state)


# Feature: flappy-kiro, Property 8: Collision ends the run, and only collision ends the run
# **Validates: Requirements 3.1**
@settings(max_examples=300)
@given(state=arbitrary_states(), seed=st.integers(min_value=0, max_value=10_000))
def test_step_stops_running_iff_collision(state, seed):
    after = step(state, rng=random.Random(seed))
    assert after.running == (not expected_collision(after))
    assert after.running == (not check_collision(after))


# Feature: flappy-kiro, Property 8: Collision ends the run, and only collision ends the run
# **Validates: Requirements 3.1**
@settings(max_examples=100)
@given(
    seed=st.integers(min_value=0, max_value=10_000),
    actions=st.lists(st.booleans(), min_size=1, max_size=200),
)
def test_played_game_runs_until_first_collision(seed, actions):
    """Along a real play-through, running flips to False exactly when a collision occurs."""
    rng = random.Random(seed)
    state = new_game(rng=rng)
    for do_flap in actions:
        if not state.running:
            break
        if do_flap:
            state = flap(state)
        state = step(state, rng=rng)
        assert state.running == (not expected_collision(state))

import os
import random
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from dataclasses import replace
from hypothesis import given, settings, strategies as st
from game_logic import (
    SCREEN_WIDTH, SCREEN_HEIGHT, Bird, GameState, WallPair,
    gap_size_for_score, new_game, scroll_speed_for_score, step,
)


@st.composite
def states_with_walls(draw):
    score = draw(st.integers(0, 200))
    gap = gap_size_for_score(score)
    n = draw(st.integers(1, 4))
    xs = sorted(draw(st.lists(
        st.floats(0, SCREEN_WIDTH, allow_nan=False, allow_infinity=False),
        min_size=n, max_size=n)))
    walls = [
        WallPair(x=x, gap_top=draw(st.floats(60, 600 - gap - 60)), gap_size=gap,
                 passed=draw(st.booleans()))
        for x in xs
    ]
    bird = Bird(x=100, y=draw(st.floats(100, 500)), velocity_y=0.0)
    return GameState(bird=bird, walls=walls, score=score, running=True)


# Feature: flappy-kiro, Property 3: Walls scroll left every tick and spawning never starves
# **Validates: Requirements 2.1**
@settings(max_examples=100)
@given(states_with_walls(), st.integers(0, 2**32 - 1))
def test_existing_walls_scroll_left_by_current_speed(state, seed):
    speed = scroll_speed_for_score(state.score)
    old_xs = [w.x for w in state.walls]
    new_state = step(state, rng=random.Random(seed))
    # Existing pairs keep their order at the front of the list; any spawned pair is appended.
    assert len(new_state.walls) >= len(old_xs)
    for old_x, wall in zip(old_xs, new_state.walls):
        assert wall.x == old_x - speed


# Feature: flappy-kiro, Property 3: Walls scroll left every tick and spawning never starves
# **Validates: Requirements 2.1**
@settings(max_examples=100, deadline=None)
@given(st.integers(1, 1500), st.integers(0, 2**32 - 1), st.integers(0, 100))
def test_wall_list_never_empty_over_many_steps(n_steps, seed, start_score):
    rng = random.Random(seed)
    state = new_game(rng=rng)
    state = replace(state, score=start_score)
    for _ in range(n_steps):
        # Keep the run alive so only the wall spawning logic is exercised.
        state = replace(state, running=True,
                        bird=Bird(x=state.bird.x, y=SCREEN_HEIGHT / 2, velocity_y=0.0))
        state = step(state, rng=rng)
        assert len(state.walls) > 0

import os
import random
import sys

from hypothesis import given, settings, strategies as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from game_logic import (  # noqa: E402
    BASE_GAP_SIZE,
    BASE_SCROLL_SPEED,
    flap,
    gap_size_for_score,
    new_game,
    scroll_speed_for_score,
    step,
)


# Feature: flappy-kiro, Property 7: A new game always starts fresh at base difficulty
# **Validates: Requirements 2.6, 3.3**
@settings(max_examples=100, deadline=None)
@given(
    seed=st.integers(min_value=0, max_value=2**32 - 1),
    actions=st.lists(st.booleans(), min_size=0, max_size=300),
)
def test_new_game_starts_fresh_at_base_difficulty(seed, actions):
    rng = random.Random(seed)

    # Play a prior game (flap on True, otherwise just step) until it ends or actions run out.
    prior = new_game(rng=rng)
    for do_flap in actions:
        if do_flap:
            prior = flap(prior)
        prior = step(prior, rng=rng)
    prior_wall_ids = {id(w) for w in prior.walls}

    fresh = new_game(rng=random.Random(seed + 1))

    assert fresh.score == 0
    assert fresh.running is True
    assert fresh.bird.velocity_y == 0.0
    assert scroll_speed_for_score(fresh.score) == BASE_SCROLL_SPEED
    assert gap_size_for_score(fresh.score) == BASE_GAP_SIZE
    # No wall objects shared with the prior game, and no wall already passed.
    assert all(id(w) not in prior_wall_ids for w in fresh.walls)
    assert all(not w.passed for w in fresh.walls)
    assert fresh.walls is not prior.walls
    assert all(w.gap_size == BASE_GAP_SIZE for w in fresh.walls)

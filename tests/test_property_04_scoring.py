import os
import random
import sys

from hypothesis import given, settings, strategies as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from game_logic import (  # noqa: E402
    Bird,
    GameState,
    WallPair,
    GRAVITY,
    SCREEN_WIDTH,
    scroll_speed_for_score,
    gap_size_for_score,
    step,
)


def _state(score, bird_x, wall_offset, gap_center_offset):
    """Running state with one wall `wall_offset` px ahead of the bird (>= 0).

    The gap is placed around the bird so the bird stays safe for the ticks tested.
    """
    gap = gap_size_for_score(score)
    bird_y = 300.0
    gap_top = bird_y - gap / 2 + gap_center_offset
    wall = WallPair(x=bird_x + wall_offset, gap_top=gap_top, gap_size=gap)
    return GameState(bird=Bird(x=bird_x, y=bird_y, velocity_y=-GRAVITY), walls=[wall], score=score)


# Feature: flappy-kiro, Property 4: Passing a wall pair scores exactly once
# **Validates: Requirements 2.2**
@settings(max_examples=100)
@given(
    score=st.integers(min_value=0, max_value=200),
    bird_x=st.floats(min_value=50, max_value=200),
    frac=st.floats(min_value=0.0, max_value=0.999),
    gap_center_offset=st.floats(min_value=-10, max_value=10),
    seed=st.integers(min_value=0, max_value=10_000),
    extra_steps=st.integers(min_value=1, max_value=5),
)
def test_passing_wall_pair_scores_exactly_once(
    score, bird_x, frac, gap_center_offset, seed, extra_steps
):
    speed = scroll_speed_for_score(score)
    # Wall is at or ahead of the bird now and falls behind it after one step.
    wall_offset = frac * speed
    state = _state(score, bird_x, wall_offset, gap_center_offset)
    target = state.walls[0]
    assert target.x >= state.bird.x and not target.passed
    rng = random.Random(seed)

    after = step(state, rng=rng)

    # The pair is passed and score rose by exactly 1.
    assert after.score == score + 1
    passed_walls = [w for w in after.walls if w.passed]
    assert len(passed_walls) == 1
    assert passed_walls[0].x < after.bird.x

    # Further steps never score for the same pair again.
    current = after
    for _ in range(extra_steps):
        current = step(current, rng=rng)
        assert current.score == after.score or current.score == after.score + 1
        # Any additional point must come from a different (newly passed) pair,
        # which cannot happen this soon: the next pair spawns at SCREEN_WIDTH.
        assert current.score == after.score
    assert SCREEN_WIDTH > after.bird.x + extra_steps * scroll_speed_for_score(after.score)


# Feature: flappy-kiro, Property 4: Passing a wall pair scores exactly once
# **Validates: Requirements 2.2**
@settings(max_examples=100)
@given(
    score=st.integers(min_value=0, max_value=200),
    bird_x=st.floats(min_value=50, max_value=200),
    behind=st.floats(min_value=1, max_value=40),
    seed=st.integers(min_value=0, max_value=10_000),
)
def test_already_passed_pair_does_not_score_again(score, bird_x, behind, seed):
    gap = gap_size_for_score(score)
    wall = WallPair(x=bird_x - behind, gap_top=300.0 - gap / 2, gap_size=gap, passed=True)
    state = GameState(
        bird=Bird(x=bird_x, y=300.0, velocity_y=-GRAVITY), walls=[wall], score=score
    )
    after = step(state, rng=random.Random(seed))
    assert after.score == score

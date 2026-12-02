"""Unit tests for edge cases in game_logic. Validates: Requirements 1.1, 2.4, 2.5, 3.1."""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

import game_logic as gl  # noqa: E402


def _state(y=300.0, vy=2.0, running=True, walls=None, score=0):
    return gl.GameState(
        bird=gl.Bird(x=100, y=y, velocity_y=vy),
        walls=[] if walls is None else walls,
        score=score,
        running=running,
    )


def test_flap_on_stopped_state_is_noop():
    s = _state(running=False)
    out = gl.flap(s)
    assert out.bird.velocity_y == 2.0
    assert out.running is False
    assert out == s


def test_step_on_stopped_state_is_noop():
    s = _state(running=False)
    out = gl.step(s, rng=random.Random(0))
    assert out == s


def test_bird_at_ground_boundary_collides():
    s = _state(y=gl.GROUND_Y - gl.BIRD_RADIUS)
    assert gl.check_collision(s)


def test_bird_at_ceiling_boundary_collides():
    s = _state(y=gl.CEILING_Y + gl.BIRD_RADIUS)
    assert gl.check_collision(s)


def test_bird_just_inside_bounds_does_not_collide():
    assert not gl.check_collision(_state(y=gl.GROUND_Y - gl.BIRD_RADIUS - 1))
    assert not gl.check_collision(_state(y=gl.CEILING_Y + gl.BIRD_RADIUS + 1))


def test_difficulty_level_boundaries():
    assert [gl.difficulty_level(s) for s in (9, 10, 11, 19, 20)] == [0, 1, 1, 1, 2]


def test_score_zero_uses_base_speed_and_gap():
    assert gl.scroll_speed_for_score(0) == gl.BASE_SCROLL_SPEED
    assert gl.gap_size_for_score(0) == gl.BASE_GAP_SIZE


def test_new_game_initial_state():
    g = gl.new_game(rng=random.Random(1))
    assert g.running is True
    assert g.score == 0
    assert len(g.walls) > 0

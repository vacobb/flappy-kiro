"""Pure game logic for Flappy Kiro. No browser imports (no `js`, no `pyscript`)."""

import random
from dataclasses import dataclass, field, replace
from typing import List

GRAVITY = 0.4            # px/frame^2
FLAP_VELOCITY = -7.0     # px/frame (negative = up)
MAX_FALL_SPEED = 10.0    # px/frame

BIRD_RADIUS = 16         # px

BASE_SCROLL_SPEED = 3.0
SPEED_STEP = 0.5
MAX_SCROLL_SPEED = 8.0

BASE_GAP_SIZE = 170
GAP_STEP = 10
MIN_GAP_SIZE = 90

DIFFICULTY_SCORE_INTERVAL = 10

WALL_WIDTH = 60
WALL_SPACING = 220

SCREEN_WIDTH = 480
SCREEN_HEIGHT = 640
GROUND_Y = 600
CEILING_Y = 0

GAP_MARGIN = 60          # min distance between a gap and the ceiling/ground

JACKPOT_INTERVAL = 10    # a jackpot triggers each time the score reaches a multiple of this
JACKPOT_BONUS = 5        # extra points awarded by a jackpot
JACKPOT_SYMBOLS = ["7", "BAR", "CHERRY", "BELL", "STAR"]
PUNS = [
    "You really rolled the dice on that one!",
    "Looks like Lady Luck flew the coop!",
    "That flight was a real long shot!",
    "Ghosty hit the jackpot... of walls!",
    "Don't worry, what happens in Vegas stays in Vegas!",
    "You were on a roll, then the odds caught up!",
    "Time to double down and try again!",
    "That's a wrap. Ace your next run!",
    "You can't win them all, but you can flap them all!",
    "Boo-yah! Even the slot machines felt that one!",
]


@dataclass
class Bird:
    x: float
    y: float
    velocity_y: float = 0.0


@dataclass
class WallPair:
    x: float
    gap_top: float
    gap_size: float
    passed: bool = False


@dataclass
class GameState:
    bird: Bird
    walls: List[WallPair] = field(default_factory=list)
    score: int = 0
    running: bool = True


def difficulty_level(score: int) -> int:
    return score // DIFFICULTY_SCORE_INTERVAL


def scroll_speed_for_score(score: int) -> float:
    return min(BASE_SCROLL_SPEED + difficulty_level(score) * SPEED_STEP, MAX_SCROLL_SPEED)


def gap_size_for_score(score: int) -> int:
    return max(BASE_GAP_SIZE - difficulty_level(score) * GAP_STEP, MIN_GAP_SIZE)


def _make_wall(x: float, score: int, rng) -> WallPair:
    gap = gap_size_for_score(score)
    low = GAP_MARGIN
    high = GROUND_Y - gap - GAP_MARGIN
    gap_top = rng.uniform(low, high)
    return WallPair(x=x, gap_top=gap_top, gap_size=gap)


def new_game(seed_x: float = 100, seed_y: float = SCREEN_HEIGHT / 2, rng=None) -> GameState:
    rng = rng or random
    return GameState(
        bird=Bird(x=seed_x, y=seed_y, velocity_y=0.0),
        walls=[_make_wall(SCREEN_WIDTH, 0, rng)],
        score=0,
        running=True,
    )


def flap(state: GameState) -> GameState:
    if not state.running:
        return state
    return replace(state, bird=replace(state.bird, velocity_y=FLAP_VELOCITY))


def _circle_hits_rect(cx, cy, r, left, top, right, bottom) -> bool:
    nx = min(max(cx, left), right)
    ny = min(max(cy, top), bottom)
    dx = cx - nx
    dy = cy - ny
    return dx * dx + dy * dy < r * r


def check_collision(state: GameState) -> bool:
    bird = state.bird
    r = BIRD_RADIUS
    if bird.y + r >= GROUND_Y or bird.y - r <= CEILING_Y:
        return True
    for wall in state.walls:
        left = wall.x
        right = wall.x + WALL_WIDTH
        # Top rectangle (ceiling to gap) and bottom rectangle (gap to ground).
        if _circle_hits_rect(bird.x, bird.y, r, left, CEILING_Y, right, wall.gap_top):
            return True
        if _circle_hits_rect(bird.x, bird.y, r, left, wall.gap_top + wall.gap_size, right, GROUND_Y):
            return True
    return False


def step(state: GameState, dt_frames: float = 1.0, rng=None) -> GameState:
    if not state.running:
        return state
    rng = rng or random

    velocity = min(state.bird.velocity_y + GRAVITY * dt_frames, MAX_FALL_SPEED)
    bird = Bird(x=state.bird.x, y=state.bird.y + velocity * dt_frames, velocity_y=velocity)

    speed = scroll_speed_for_score(state.score)
    walls = [replace(w, x=w.x - speed * dt_frames) for w in state.walls]

    # Spawn a new pair when the rightmost one has scrolled in far enough.
    if not walls or walls[-1].x <= SCREEN_WIDTH - WALL_SPACING:
        walls.append(_make_wall(SCREEN_WIDTH, state.score, rng))

    # Remove pairs that are fully off-screen.
    walls = [w for w in walls if w.x + WALL_WIDTH > 0]

    # Score when a pair's leading edge falls behind the bird for the first time.
    score = state.score
    for i, w in enumerate(walls):
        if not w.passed and w.x < bird.x:
            walls[i] = replace(w, passed=True)
            score += 1

    new_state = GameState(bird=bird, walls=walls, score=score, running=True)
    if check_collision(new_state):
        new_state.running = False
    return new_state


def random_pun() -> str:
    return random.choice(PUNS)


def update_high_score(current: int, final: int) -> int:
    return max(current, final)


def jackpot_milestone(score: int) -> int:
    """Highest jackpot threshold (multiple of JACKPOT_INTERVAL) at or below score."""
    return (score // JACKPOT_INTERVAL) * JACKPOT_INTERVAL


def jackpot_due(score: int, last_milestone: int) -> bool:
    """True when score has reached a jackpot threshold not yet awarded."""
    return jackpot_milestone(score) > last_milestone


def award_jackpot(state: GameState) -> GameState:
    return replace(state, score=state.score + JACKPOT_BONUS)


def spin_result(rng=None) -> List[str]:
    rng = rng or random
    return [rng.choice(JACKPOT_SYMBOLS) for _ in range(3)]

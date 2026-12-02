# Design Document

## Overview

Flappy Kiro is a single-page browser game built with PyScript. `app/index.html` loads `app/main.py`, which draws everything on an HTML canvas and drives the game loop via `requestAnimationFrame` (through PyScript's browser bindings). The game is a Flappy-Bird-style endless scroller: Ghosty flies through gaps between pairs of walls, scrolling against a Las Vegas night skyline, with difficulty increasing every 10 points.

To satisfy the "game logic free of browser imports" constraint, the game is split into two layers:

- **Pure logic layer** (`app/game_logic.py`): physics, collision detection, scoring, and difficulty progression. Plain Python, no `js`/`pyscript` imports, importable by `pytest`/`hypothesis` tests.
- **Presentation layer** (`app/main.py`): PyScript/canvas rendering, input handling, audio playback, `localStorage` access, and the game loop. Imports the logic layer and calls it each frame.

This is a quick workshop prototype, so the design favors a small number of simple modules over a layered architecture.

## Architecture

```mermaid
flowchart TD
    subgraph Browser
        HTML[app/index.html] --> Main[app/main.py]
        Main -->|canvas draw calls| Canvas[HTML Canvas]
        Main -->|play| Audio[jump.wav / game_over.wav]
        Main -->|get/set high score| LS[localStorage]
        Main -->|draw| Img[ghosty.png]
    end
    Main -->|calls each frame| Logic[app/game_logic.py]
    Logic -->|pure functions, dataclasses| Main
```

- `app/index.html`: minimal HTML shell, loads PyScript from the official CDN, declares the canvas, and loads `main.py` via `<py-script src="./main.py">` (relative paths so it works under `/app/`).
- `app/main.py`: owns the `GameState`, the animation loop, input listeners (`keydown` for space, `click`), drawing routines (skyline, sign, walls, Ghosty, HUD, game-over screen), audio playback, and localStorage read/write for the high score. Delegates all rules to `game_logic.py`.
- `app/game_logic.py`: pure, deterministic functions/dataclasses used by `main.py` and directly by tests.
- `app/assets/`: `ghosty.png`, `jump.wav`, `game_over.wav` — unchanged, referenced with relative paths (`./assets/...`) so they resolve under `/app/`.

## Components and Interfaces

### `game_logic.py`

Tuning constants (workshop-appropriate, simple round numbers; units are canvas pixels and frames at an assumed 60 FPS step):

```python
GRAVITY = 0.4            # px/frame^2, added to vertical velocity each tick
FLAP_VELOCITY = -7.0      # px/frame, vertical velocity set on flap (negative = up)
MAX_FALL_SPEED = 10.0     # px/frame, terminal velocity cap

BIRD_RADIUS = 16          # px, collision radius for Ghosty

BASE_SCROLL_SPEED = 3.0   # px/frame, wall + background scroll speed at score 0
SPEED_STEP = 0.5          # px/frame added per difficulty level
MAX_SCROLL_SPEED = 8.0    # px/frame, cap so the game stays playable

BASE_GAP_SIZE = 170       # px, vertical gap between wall pair at score 0
GAP_STEP = 10             # px removed per difficulty level
MIN_GAP_SIZE = 90         # px, floor so a gap is always passable (> BIRD_RADIUS*2)

DIFFICULTY_SCORE_INTERVAL = 10  # score points per difficulty level

WALL_WIDTH = 60           # px
WALL_SPACING = 220        # px between the leading edges of consecutive wall pairs

SCREEN_WIDTH = 480        # px
SCREEN_HEIGHT = 640       # px
GROUND_Y = 600            # px, y-coordinate of the ground line
CEILING_Y = 0             # px, top of screen
```

Difficulty level is derived from score, not tracked separately:

```python
def difficulty_level(score: int) -> int:
    """Number of completed difficulty steps for a given score."""
    return score // DIFFICULTY_SCORE_INTERVAL

def scroll_speed_for_score(score: int) -> float:
    level = difficulty_level(score)
    return min(BASE_SCROLL_SPEED + level * SPEED_STEP, MAX_SCROLL_SPEED)

def gap_size_for_score(score: int) -> int:
    level = difficulty_level(score)
    return max(BASE_GAP_SIZE - level * GAP_STEP, MIN_GAP_SIZE)
```

Core data types:

```python
@dataclass
class Bird:
    x: float
    y: float
    velocity_y: float = 0.0

@dataclass
class WallPair:
    x: float           # leading (left) edge
    gap_top: float      # y where the gap starts
    gap_size: float      # fixed at creation time, from gap_size_for_score(score at creation)
    passed: bool = False  # True once the bird has scored for this pair

@dataclass
class GameState:
    bird: Bird
    walls: list[WallPair]
    score: int = 0
    running: bool = True  # False once crashed
```

Pure functions operating on these types:

```python
def new_game(seed_x: float = 100, seed_y: float = SCREEN_HEIGHT / 2) -> GameState: ...

def flap(state: GameState) -> GameState:
    """Sets bird.velocity_y to FLAP_VELOCITY. No-op if state is not running."""

def step(state: GameState, dt_frames: float = 1.0, rng=None) -> GameState:
    """
    Advances one tick:
    - applies gravity to bird velocity (capped at MAX_FALL_SPEED), updates bird.y
    - scrolls walls left at scroll_speed_for_score(state.score)
    - spawns a new WallPair when the rightmost pair has scrolled in far enough
      (using gap_size_for_score(state.score) at spawn time), using rng to
      randomize gap_top within the playable vertical range
    - removes wall pairs that have scrolled fully off-screen
    - increments score when the bird's x passes a pair's x for the first time
      (marking that pair passed)
    - sets running = False if check_collision(state) is True
    Returns a new GameState (does not mutate the input).
    """

def check_collision(state: GameState) -> bool:
    """True if the bird overlaps the ground, the ceiling, or any wall pair's
    top/bottom rectangles, using BIRD_RADIUS as a circle vs. rectangle test."""

def random_pun() -> str:
    """Returns a random family-friendly Las Vegas pun from a fixed list,
    using the stdlib `random` module."""
```

`main.py` responsibilities (not pure, not unit-tested beyond manual play):

- Maintain one `GameState` plus UI-only state (`screen: "playing" | "game_over"`, current pun text).
- On `keydown` (space) or `click`:
  - if playing: call `flap(state)`, play `jump.wav`.
  - if game over: start a new run (`new_game()`, reset difficulty via score=0, pick nothing yet) and switch to `playing`.
- On each animation frame: if playing, call `step(state)`; if `state.running` became False this frame, play `game_over.wav`, pick `random_pun()`, update high score in `localStorage` if `state.score` exceeds the stored value, switch to `game_over`.
- Drawing: skyline + "Welcome to Fabulous Las Vegas" sign + fountains (static/background, parallax optional but not required), wall pairs, Ghosty (`ghosty.png`, rotated slightly with velocity for feel — cosmetic, not covered by logic tests), HUD (current score, high score), and the game-over overlay (final score + pun).
- High score persistence: read `localStorage.getItem("flappyKiroHighScore")` on load (default `0`); write via `localStorage.setItem` whenever a new high score is reached.

## Data Models

No server or file storage. The only persisted state is the high score, stored client-side:

- **localStorage key**: `flappyKiroHighScore`
- **value**: string-encoded non-negative integer (e.g. `"42"`); treated as `0` if missing or unparseable.

In-memory models are the dataclasses above (`Bird`, `WallPair`, `GameState`), scoped to a single run and rebuilt by `new_game()` on restart.

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

These properties cover `app/game_logic.py` only, since that is the pure, browser-free layer. Rendering, audio playback, input wiring, and `localStorage` persistence are UI-layer side effects in `app/main.py` and are covered by manual play-testing instead (see Testing Strategy).

### Property 1: Flap sets upward velocity

For any running `GameState`, calling `flap` on it SHALL set the bird's `velocity_y` to exactly `FLAP_VELOCITY`, regardless of the bird's prior velocity or position.

**Validates: Requirements 1.1**

### Property 2: Gravity increases downward velocity up to the cap

For any running `GameState` with no flap applied, calling `step` SHALL either increase `bird.velocity_y` by `GRAVITY` or leave it at `MAX_FALL_SPEED` if it is already at or above that cap, and `bird.y` SHALL increase by the resulting velocity.

**Validates: Requirements 1.2**

### Property 3: Walls scroll left every tick and spawning never starves

For any running `GameState` with one or more wall pairs, calling `step` SHALL decrease every existing wall pair's `x` by the current `scroll_speed_for_score(state.score)`. Over any sequence of many consecutive `step` calls on a running game, the wall list SHALL never become empty (new pairs are spawned before or as old ones scroll off-screen).

**Validates: Requirements 2.1**

### Property 4: Passing a wall pair scores exactly once

For any `GameState` and wall pair whose `x` is at or ahead of the bird's `x` before a `step` and whose `x` falls behind the bird's `x` as a result of that `step`, the pair SHALL be marked `passed` and `state.score` SHALL increase by exactly 1. Calling `step` again after a pair is already marked `passed` SHALL NOT increase the score again for that same pair.

**Validates: Requirements 2.2**

### Property 5: Scroll speed is non-decreasing in score and capped

For all scores `s1 <= s2`, `scroll_speed_for_score(s1) <= scroll_speed_for_score(s2) <= MAX_SCROLL_SPEED`, and for any score that is a multiple of `DIFFICULTY_SCORE_INTERVAL` greater than 0 (below the cap), `scroll_speed_for_score(score) > scroll_speed_for_score(score - 1)`.

**Validates: Requirements 2.4**

### Property 6: Gap size is non-increasing in score and floored

For all scores `s1 <= s2`, `gap_size_for_score(s1) >= gap_size_for_score(s2) >= MIN_GAP_SIZE`, and for any score that is a multiple of `DIFFICULTY_SCORE_INTERVAL` greater than 0 (above the floor), `gap_size_for_score(score) < gap_size_for_score(score - 1)`.

**Validates: Requirements 2.5**

### Property 7: A new game always starts fresh at base difficulty

For any call to `new_game`, the returned `GameState` SHALL have `score == 0`, `running == True`, and no wall pairs that existed in any prior game, so that `scroll_speed_for_score(state.score) == BASE_SCROLL_SPEED` and `gap_size_for_score(state.score) == BASE_GAP_SIZE` hold immediately after creation.

**Validates: Requirements 2.6, 3.3**

### Property 8: Collision ends the run, and only collision ends the run

For any `GameState`, `check_collision(state)` SHALL return `True` if and only if the bird's circle (center `bird.y`, radius `BIRD_RADIUS`) overlaps the ground, the ceiling, or the solid (non-gap) region of some wall pair at the bird's `x`. For any running `GameState`, calling `step` SHALL set `running` to `False` if and only if `check_collision` is `True` for the resulting bird/wall positions.

**Validates: Requirements 3.1**

### Property 9: High score only increases, never decreases

For any current high score and any final run score, the updated high score (`max(current_high_score, final_score)`) SHALL be greater than or equal to the current high score, and SHALL equal the final score whenever the final score exceeds the current high score.

**Validates: Requirements 4.2**

### Property 10: Random pun is always one of the known puns

For any call to `random_pun`, the returned string SHALL be a non-empty member of the fixed Las Vegas pun list, never a value outside that list.

**Validates: Requirements 5.1**

## Error Handling

This is a small client-side game with no network calls and no untrusted structured input, so error handling is minimal and defensive rather than exhaustive:

- **localStorage access** (`main.py`): wrap `localStorage.getItem`/`setItem` calls in `try/except`. If reading fails or the stored value is missing/unparseable, treat the high score as `0`. If writing fails (e.g. storage disabled), ignore the error and keep playing — losing high-score persistence should never crash the game.
- **Asset loading** (`main.py`): if an audio or image asset fails to load, log to the browser console via `js.console.error` and continue the game loop without that asset (e.g. skip the sound, draw a placeholder rectangle for Ghosty) rather than throwing.
- **Game logic invariants** (`game_logic.py`): `step` and `flap` should be no-ops (return the state unchanged, or only advance background/score bookkeeping as specified) when `state.running` is `False`, so a stray input after a crash can't corrupt state before `new_game()` is called. `gap_size_for_score` and `scroll_speed_for_score` are pure arithmetic with explicit floors/caps, so they cannot produce invalid (negative or runaway) values regardless of how high the score climbs.
- **Input handling** (`main.py`): space/click handlers are idempotent — calling `flap` multiple times in quick succession simply resets velocity each time; no special debouncing is required.

## Testing Strategy

**Unit tests** (`tests/`, using `pytest`, importing only `app/game_logic.py`):
- `new_game()` returns `running=True`, `score=0`, and a non-empty initial wall list.
- `flap()` on a non-running state is a no-op.
- `step()` on a non-running state is a no-op.
- A bird exactly at the ground/ceiling boundary is treated as a collision (boundary/edge case).
- `difficulty_level()` at exact boundaries (9, 10, 11, 19, 20) returns the expected level.
- `scroll_speed_for_score()` and `gap_size_for_score()` at score 0 equal `BASE_SCROLL_SPEED`/`BASE_GAP_SIZE` exactly.
- `random_pun()` returns a non-empty string (smoke check alongside the property test).

**Property-based tests** (`tests/`, using `pytest` + `hypothesis`, minimum 100 iterations per test via Hypothesis's default `max_examples=100` or an explicit `@settings(max_examples=100)`):
- One Hypothesis test per correctness property above (Properties 1–10), each tagged with a comment referencing the design property, e.g. `# Feature: flappy-kiro, Property 2: Gravity increases downward velocity up to the cap`.
- Generators: random floats/ints for bird position and velocity (within/around the screen bounds, including out-of-bounds values to exercise collision edges), random non-negative scores, random `GameState` instances built from `new_game()` plus a random number of `step`/`flap` calls, and random sequences of step counts to probe the wall-spawn-never-empty invariant in Property 3.

**Manual / exploratory testing** (not automated, since it requires a browser):
- Verify `jump.wav` and `game_over.wav` play at the right moments.
- Verify Ghosty renders from `ghosty.png` and the skyline/sign/fountains render per Requirement 6.
- Verify the score and high score HUD display correctly during play and that the high score persists across a page reload (`localStorage`).
- Verify the game-over screen shows the final score and a pun, and that space/click restarts the run.
- Verify the game is reachable and playable at `http://localhost:8081/app/` (relative asset paths resolve correctly).

PBT is appropriate here because `game_logic.py` is a pure, deterministic module with a clear input/output boundary and meaningful behavior variation across a large input space (positions, velocities, scores) — exactly the kind of physics/scoring logic PBT is designed for. Rendering, audio, input wiring, and `localStorage` are excluded from PBT per the design above and are covered by manual testing instead, since they are side-effecting browser integrations rather than pure logic.

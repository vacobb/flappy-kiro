# Implementation Plan: Flappy Kiro

## Overview

The game is written in Python (PyScript in the browser). The plan first builds the pure logic module `app/game_logic.py` with no browser imports. It then adds the HTML shell and the canvas/PyScript layer in `app/main.py`, and finishes by wiring the Las Vegas backdrop into the draw loop. Test sub-tasks are optional (marked `*`) and live in `tests/` using `pytest` and `hypothesis`, which must never be imported from `app/`.

## Tasks

- [ ] 1. Implement the pure game logic module
  - [ ] 1.1 Create `app/game_logic.py`
    - Define the tuning constants, the `Bird`, `WallPair` and `GameState` dataclasses, and `difficulty_level`, `scroll_speed_for_score`, `gap_size_for_score`
    - Implement `new_game`, `flap`, `step` (gravity, scrolling, spawning, off-screen removal, scoring, collision), `check_collision`, `random_pun` (fixed list of family-friendly Las Vegas puns) and `update_high_score` (returns `max(current, final)`)
    - `flap` and `step` return the state unchanged when `running` is False
    - Import no `js` or `pyscript` modules
    - _Requirements: 1.1, 1.2, 2.1, 2.2, 2.4, 2.5, 2.6, 3.1, 3.3, 4.2, 5.1_

  - [ ]* 1.2 Write property test for flap
    - **Property 1: Flap sets upward velocity**
    - **Validates: Requirements 1.1**
    - File: `tests/test_property_01_flap.py`

  - [ ]* 1.3 Write property test for gravity
    - **Property 2: Gravity increases downward velocity up to the cap**
    - **Validates: Requirements 1.2**
    - File: `tests/test_property_02_gravity.py`

  - [ ]* 1.4 Write property test for wall scrolling and spawning
    - **Property 3: Walls scroll left every tick and spawning never starves**
    - **Validates: Requirements 2.1**
    - File: `tests/test_property_03_walls.py`

  - [ ]* 1.5 Write property test for scoring
    - **Property 4: Passing a wall pair scores exactly once**
    - **Validates: Requirements 2.2**
    - File: `tests/test_property_04_scoring.py`

  - [ ]* 1.6 Write property test for scroll speed
    - **Property 5: Scroll speed is non-decreasing in score and capped**
    - **Validates: Requirements 2.4**
    - File: `tests/test_property_05_speed.py`

  - [ ]* 1.7 Write property test for gap size
    - **Property 6: Gap size is non-increasing in score and floored**
    - **Validates: Requirements 2.5**
    - File: `tests/test_property_06_gap.py`

  - [ ]* 1.8 Write property test for new game
    - **Property 7: A new game always starts fresh at base difficulty**
    - **Validates: Requirements 2.6, 3.3**
    - File: `tests/test_property_07_new_game.py`

  - [ ]* 1.9 Write property test for collisions
    - **Property 8: Collision ends the run, and only collision ends the run**
    - **Validates: Requirements 3.1**
    - File: `tests/test_property_08_collision.py`

  - [ ]* 1.10 Write property test for high score
    - **Property 9: High score only increases, never decreases**
    - **Validates: Requirements 4.2**
    - File: `tests/test_property_09_high_score.py`

  - [ ]* 1.11 Write property test for puns
    - **Property 10: Random pun is always one of the known puns**
    - **Validates: Requirements 5.1**
    - File: `tests/test_property_10_pun.py`

  - [ ]* 1.12 Write unit tests for edge cases
    - Cover `flap`/`step` on a non-running state, bird at ground and ceiling boundaries, and `difficulty_level` at 9, 10, 11, 19 and 20
    - File: `tests/test_game_logic_units.py`
    - _Requirements: 1.1, 2.4, 2.5, 3.1_

- [ ] 2. Build the browser layer
  - [ ] 2.1 Create `app/index.html`
    - Load PyScript from the official PyScript CDN
    - Add a 480x640 canvas
    - Load `main.py` and `game_logic.py` with relative paths so they resolve under `/app/`
    - _Requirements: 1.1, 2.3_

  - [ ] 2.2 Create `app/main.py` with the game loop and gameplay drawing
    - Hold the `GameState` plus the `playing` / `game_over` screen state and the current pun
    - Drive the loop with `requestAnimationFrame`
    - On space or click, flap and play `./assets/jump.wav` while playing, and start a new run (`new_game()`) on the game over screen
    - On the frame where `running` turns False, play `./assets/game_over.wav`, pick `random_pun()`, update the high score and switch to `game_over`
    - Draw the wall pairs, Ghosty from `./assets/ghosty.png` (placeholder rectangle if the image fails to load), the HUD with score and high score, and the game over overlay with final score and pun, following `img/example-ui.png`
    - Read and write the high score in `localStorage` under `flappyKiroHighScore`, wrapped in `try/except` (missing or unparseable values count as 0)
    - Log asset load failures with `js.console.error` and keep running
    - _Requirements: 1.1, 1.2, 1.3, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 3.1, 3.2, 3.3, 4.1, 4.2, 4.3, 5.1, 6.3_

  - [ ] 2.3 Add the Las Vegas backdrop to `app/main.py`
    - Draw the night sky and skyline with neon-lit casino towers and dancing fountains
    - Draw the "Welcome to Fabulous Las Vegas" sign: a horizontally stretched diamond with pointed top and bottom, a bulb-lined border, round white silver dollar discs, and a star on top
    - Call the backdrop drawing first in each frame so the walls, Ghosty and HUD draw on top
    - Keep all visuals and text family-friendly
    - _Requirements: 6.1, 6.2, 6.3_

- [ ] 3. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.
  - If `tests/` does not exist, there is nothing to run: mark this task done and continue.

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster prototype
- Each task references specific requirements for traceability
- Property tests validate the universal correctness properties from the design
- Serve the game with `python3 -m http.server 8081` from the project root and open `http://localhost:8081/app/`. Never use port 8080.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "2.1"] },
    { "id": 1, "tasks": ["1.2", "1.3", "1.4", "1.5", "1.6", "1.7", "1.8", "1.9", "1.10", "1.11", "1.12", "2.2"] },
    { "id": 2, "tasks": ["2.3"] },
    { "id": 3, "tasks": ["3"] }
  ]
}
```

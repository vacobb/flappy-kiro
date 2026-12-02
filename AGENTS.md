# Flappy Kiro – Agent Guide

## Constraints
- All game files live in `app/`, with `app/index.html` as the entry point.
- Game assets live in `app/assets/`.
- Tests live in `tests/`.
- Test tasks are optional in this workshop. If `tests/` does not exist yet, a checkpoint that runs the tests has nothing to run: mark it done and continue. Do not add placeholder tests.
- Serve the game from a web server on port 8081 at the path `/app/`, for example `http://localhost:8081/app/`. Never open it from `file://`.
- In the workshop environment, port 8080 runs the Kiro IDE itself. Never stop, kill or reuse a process on port 8080.

## Tech stack
- Python that runs in the browser with PyScript, loaded from the official PyScript CDN.
- Draw the game on an HTML canvas from Python. `app/index.html` loads `app/main.py`.
- No other runtime libraries and no build tools. Do not add packages to game code.
- Keep the game logic (physics, collisions, score) free of browser imports such as `js` and `pyscript`, so tests can run with plain Python.
- Dev-only exception: tests use `pytest` and `hypothesis`. These must never be imported from `app/`.

## Commands
- Run tests: `python3 -m pytest tests`
- Play: run `python3 -m http.server 8081` from the project root.

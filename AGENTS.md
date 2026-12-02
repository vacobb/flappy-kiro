# Flappy Kiro – Agent Guide

## Constraints
- All game files live in `app/`, with `app/index.html` as the entry point.
- Game assets live in `app/assets/`.
- Tests live in `tests/`.
- Test tasks are optional in this workshop. If `tests/` does not exist yet, a checkpoint that runs the tests has nothing to run: mark it done and continue. Do not add placeholder tests.
- Serve the game from a web server on port 8081 at the path `/app/`, for example `http://localhost:8081/app/`. Never open it from `file://`.
- In the workshop environment, port 8080 runs the Kiro IDE itself. Never stop, kill or reuse a process on port 8080.

## Tech stack
- Plain HTML, CSS and JavaScript (ES modules) using the Canvas 2D API.
- No runtime libraries, frameworks or build tools. Do not add npm packages to game code.
- Dev-only exception: tests use Node's built-in test runner and `fast-check`. These must never be imported from `app/`.

## Commands
- Run tests: `npm test`
- Play: run `npx --yes http-server -p 8081 -c-1` from the project root.

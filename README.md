# Flappy Kiro

Flappy Kiro is a Flappy Bird-style browser game starring Ghosty, the Kiro mascot, flying through a Las Vegas night skyline. It was built during a builder session at AWS re:Invent 2026 to show how Kiro can take a project from requirements to a working, tested game.

![Flappy Kiro UI](img/example-ui.png)

## Gameplay

- Press space or click to flap. Gravity pulls Ghosty down.
- Pass through the gaps in the walls to score a point.
- Every 10 points the walls speed up and the gaps get narrower.
- Every 10 points a slot machine animation with three spinning reels plays and awards 5 bonus points. The game pauses while it runs.
- Hitting a wall, the ground or the ceiling ends the run and shows a pun. The high score is saved in the browser with `localStorage`.

## How it was built

The game was developed with Kiro, using its spec-driven workflow:

1. **Requirements** (`.kiro/specs/flappy-kiro/requirements.md`): what the game must do.
2. **Design** (`.kiro/specs/flappy-kiro/design.md`): the architecture and the correctness properties to verify.
3. **Tasks** (`.kiro/specs/flappy-kiro/tasks.md`): a step-by-step implementation plan that Kiro worked through.

`AGENTS.md` gives Kiro the project rules: file layout, tech stack, commands and commit message format.

## Software and tools used

| Tool | Role |
| --- | --- |
| [Kiro IDE](https://kiro.dev) | AI-assisted development: specs, code generation, running commands and commits |
| [Python](https://www.python.org/) | The language for both the game logic and the browser layer |
| [PyScript](https://pyscript.net/) 2024.11.1 | Runs Python in the browser, loaded from the official PyScript CDN |
| HTML5 Canvas | Draws the game, including the skyline, wall pairs, Ghosty and the jackpot animation |
| Web Audio (`Audio` element) | Plays the jump and game over sounds |
| `localStorage` | Stores the high score |
| [pytest](https://pytest.org/) | Runs the test suite |
| [Hypothesis](https://hypothesis.readthedocs.io/) | Property-based tests for physics, collisions, scoring and difficulty |
| `python3 -m http.server` | Serves the game locally on port 8081 |
| [Git](https://git-scm.com/) and [GitHub](https://github.com/) | Version control (Conventional Commits) and hosting |

The game itself has no other runtime libraries and no build step. pytest and Hypothesis are used only for tests and are never imported from `app/`.

## Project layout

- `app/index.html`: entry point. Loads PyScript and `main.py`.
- `app/game_logic.py`: pure game logic (physics, walls, collisions, score, difficulty, jackpot rules). It has no browser imports, so tests can run it with plain Python.
- `app/main.py`: browser layer for canvas drawing, input, audio, the jackpot animation and the game loop.
- `app/assets/`: the Ghosty sprite (`ghosty.png`) and sounds (`jump.wav`, `game_over.wav`).
- `tests/`: unit tests and property-based tests.
- `.kiro/specs/flappy-kiro/`: requirements, design and task list.
- `img/`: screenshots.

## Run the game

From the project root:

```bash
python3 -m http.server 8081
```

Then open `http://localhost:8081/app/` in your browser. The game must be served over HTTP. Opening it from `file://` will not work.

## Run the tests

```bash
pip install pytest hypothesis
python3 -m pytest tests
```

## License

MIT-0. See `LICENCE.md`.

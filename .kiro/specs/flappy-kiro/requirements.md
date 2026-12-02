# Requirements Document

## Introduction

Flappy Kiro is a family-friendly, retro arcade endless scroller that runs in the browser. Ghosty, a friendly ghost, flies through gaps in pairs of walls in front of a Las Vegas night skyline. The game is written in Python with PyScript, draws on an HTML canvas, and is served from `app/index.html` at `/app/` on port 8081. The screen layout follows `img/example-ui.png`.

## Requirements

### Requirement 1: Controls

**User Story:** As a player, I want to control Ghosty with one input, so that the game is easy to play.

#### Acceptance Criteria

1. WHEN the player presses the space bar or clicks, THE Game SHALL make Ghosty fly up.
2. THE Game SHALL pull Ghosty down with gravity.
3. WHEN Ghosty flies up, THE Game SHALL play `app/assets/jump.wav`.

### Requirement 2: Endless walls

**User Story:** As a player, I want an endless run of walls that gets harder as I score, so that I can keep playing for a high score and stay challenged.

#### Acceptance Criteria

1. THE Game SHALL scroll pairs of walls, each with a gap, toward Ghosty without end.
2. WHEN Ghosty passes a pair of walls, THE Game SHALL add one point to the score.
3. THE Game SHALL draw Ghosty using `app/assets/ghosty.png`.
4. WHEN the score reaches each multiple of 10 points, THE Game SHALL increase the wall scroll speed.
5. WHEN the score reaches each multiple of 10 points, THE Game SHALL decrease the gap size of newly created pairs of walls.
6. WHEN a new run starts, THE Game SHALL reset the wall scroll speed and gap size to their starting values.

### Requirement 3: Crash and restart

**User Story:** As a player, I want crashes to end the run, so that the game has a challenge.

#### Acceptance Criteria

1. WHEN Ghosty touches a wall, the ground, or the top of the screen, THE Game SHALL end the run.
2. WHEN the run ends, THE Game SHALL play `app/assets/game_over.wav`.
3. WHEN the player presses the space bar or clicks on the game over screen, THE Game SHALL start a new run.

### Requirement 4: Score and high score

**User Story:** As a player, I want to see my score and high score, so that I can try to beat my best.

#### Acceptance Criteria

1. WHILE a run is in progress, THE Game SHALL show the current score and the high score.
2. WHEN the score exceeds the high score, THE Game SHALL update the high score.
3. THE Game SHALL save the high score in the browser so that it persists across page loads.

### Requirement 5: Game over message

**User Story:** As a player, I want a funny game over screen, so that crashing is entertaining.

#### Acceptance Criteria

1. WHEN the run ends, THE Game SHALL show a game over screen with the final score and a funny, family-friendly Las Vegas pun, chosen at random each time the run ends.

### Requirement 6: Las Vegas backdrop

**User Story:** As a player, I want a Las Vegas night backdrop, so that the game feels like Vegas.

#### Acceptance Criteria

1. THE Game SHALL draw a night-time Las Vegas skyline with neon-lit casino towers and dancing fountains.
2. THE Game SHALL draw the "Welcome to Fabulous Las Vegas" sign in the background: a horizontally stretched diamond with pointed top and bottom, a bulb-lined border, round white "silver dollar" discs, and a star on top.
3. THE Game SHALL keep all visuals and text family-friendly.

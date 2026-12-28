# Asteroids

![Illustrated vintage arcade cabinet in lavender lighting, with vector-style space graphics](assets/social-preview.jpg)

**Rotate. Fire. Survive.**

A small Python and Pygame recreation inspired by the classic Asteroids arcade game. Built as a programming exercise to explore game loops, object-oriented design, vector movement and collision detection.

[Demonstration](#demonstration) · [Quick start](#quick-start) · [Controls](#controls) · [Features](#features) · [Implementation](#implementation) · [Headless tests](#headless-tests)

The cover is illustrative artwork, not a screenshot of the running game. The actual game uses simple white outlines on a black background.

## Demonstration

![Actual Asteroids gameplay showing the player spacecraft, asteroids of different sizes and active projectiles](assets/demo-gameplay.png)

Actual gameplay captured from the running Pygame application, showing its minimalist graphics, player spacecraft, asteroid field and active projectiles.

## Quick start

Requires Python 3.12 or newer, Pygame 2.6.1 and a graphical display. Python 3.12 is a sensible starting point for the pinned Pygame version.

With Git and [uv](https://docs.astral.sh/uv/) installed:

```bash
git clone https://github.com/Jontelicious/Asteroids.git
cd Asteroids
uv sync --locked --python 3.12
uv run --locked --python 3.12 python main.py
```

Alternatively, on Linux or macOS with Python 3.12 available:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install pygame==2.6.1
python main.py
```

Run the commands from the repository root. Dependency installation may require internet access.

## Controls

| Key | Action |
| --- | --- |
| W | Move forward |
| S | Move backward |
| A | Rotate left |
| D | Rotate right |
| Space | Fire (with a short cooldown) |
| Close window | Exit the game |

## Features

- Minimalist 1280 × 720 black-and-white graphics.
- Frame-rate-limited game loop targeting 60 FPS, with delta-time-based movement.
- Random asteroid spawning from the edges of the playfield.
- Larger asteroids split into two smaller, faster fragments when hit.
- Projectile cooldown and circle-based collision checks.
- A player collision ends the run; relaunch to play again.
- Local JSON Lines diagnostic logs for sampled game state and gameplay events.

## Implementation

| File | Responsibility |
| --- | --- |
| [`main.py`](main.py) | Game loop, sprite groups, rendering and collision handling |
| [`player.py`](player.py) | Keyboard input, movement, rotation and firing |
| [`asteroid.py`](asteroid.py) | Asteroid movement and splitting |
| [`asteroidfield.py`](asteroidfield.py) | Randomized asteroid spawning |
| [`shot.py`](shot.py) | Projectile movement and rendering |
| [`circleshape.py`](circleshape.py) | Shared sprite geometry and collision checks |
| [`constants.py`](constants.py) | Game dimensions, speeds and timing |
| [`logger.py`](logger.py) | Diagnostic game-state and event logging |

Each frame checks projectile hits in asteroid group order. An asteroid takes at most one hit, and each hit consumes one projectile and logs one `asteroid_shot` event. Larger asteroids also log one `asteroid_split` event and create two fragments. Fragments can hit the player during the same frame's player collision check, but projectiles cannot hit them until the next frame.

The game writes `game_state.jsonl` and `game_events.jsonl` in the working directory when their respective logging conditions are met. Generated logs are excluded from Git. Existing logs can be replaced when a new run first writes them.

## Headless tests

From the repository root, use the locked Python 3.12 environment:

```bash
uv sync --locked --python 3.12
uv run --locked --python 3.12 python -m unittest discover -v
```

The suite uses standard-library `unittest` and Pygame without opening a window. It covers shared circle geometry, movement, firing cooldown and direction, asteroid splitting, and collision handling. Tests mock keyboard input and collision logging, so they do not write gameplay logs.

The suite does not exercise physical keyboard input or a full play session. Separate SDL dummy-driver checks exercised frame rendering, clean quit, and player collision order. Separate manual graphical verification on Linux has also been completed. This is distinct from the automated headless regression suite.

## Project status

A learning project, not a full commercial arcade port. This repository demonstrates Python and Pygame fundamentals; it does not claim feature parity with the original arcade game.

## Attribution and licensing

This project originated as a guided learning project from [Boot.dev](https://www.boot.dev/). I wrote most of the implementation while following the course. The repository may also contain course-provided code snippets, tests and supporting functions.

Subsequent development has focused on sprite reliability, projectile collision handling and headless gameplay regression tests while preserving the original arcade-style implementation.

No repository-wide open-source license is granted. Third-party and course-provided material remains subject to its respective rights and terms.

Part of my [GitHub project collection](https://github.com/Jontelicious).

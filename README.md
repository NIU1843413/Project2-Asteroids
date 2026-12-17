# Asteroids

A 2D Asteroids game written in Python with **pygame** and **NumPy**, built for the *Fundamentals of Programming I* course (Practical Lab 2). You control a spaceship in the center of the screen, rotate it, and shoot the asteroids flying towards you. If one touches the ship, the game is over.

**Authors:** Pol Perez and Nicolas Gay

## Features

- Smooth ship rotation with inertia: it speeds up while an arrow key is held and coasts to a stop after release.
- Fire-rate limit: bullets are separated by a cooldown of 6 ticks (10 shots per second at 60 ticks per second).
- Asteroids spawn just outside the screen with random sizes, speeds and spins, aimed at the ship. Each one is drawn as a cluster of overlapping circles that rotates with it.
- Vectorised collision detection with NumPy: every pair of objects is checked at once.
- Safe object removal through a queue, plus automatic cleanup of objects that leave the screen.
- **Extension (exercise 18):** a score shown on screen. Destroying an asteroid gives 20 points if its radius is below 25 and 10 points otherwise.

## Requirements

- Python 3.12 (3.10 or newer should work)
- `pygame`
- `numpy` 2.0 or newer (the code uses `np.concat`)

## Installation

```bash
git clone <https://github.com/NIU1843413/Project2-Asteroids.git>
cd <repository-folder>

python -m venv .venv
source .venv/bin/activate      # Linux / macOS
.venv\Scripts\activate         # Windows

pip install -r requirements.txt
```

Check the installation:

```bash
python -c "import pygame, numpy; print(pygame.version.ver, numpy.__version__)"
```

## Run

```bash
python scene.py
```

The window is 720x480 and the game runs at 60 ticks per second.

## Controls

| Key | Action |
|---|---|
| Left arrow | Rotate left |
| Right arrow | Rotate right |
| Space (hold) | Shoot |
| P | Pause / resume |

## Project structure

```
.
├── game_object.py    # GameObject (abstract), Player, Bullet, Asteroid
├── scene.py          # AsteroidScene: game loop, inputs, collisions, spawning, score
├── requirements.txt
└── README.md
```

### Class hierarchy

```
ABC
└── GameObject            (abstract: draw, on_collision)
    ├── Player
    ├── Bullet
    └── Asteroid

AsteroidScene             (holds a list of GameObjects)
```

- **`GameObject`** stores what every object shares (position, velocity, acceleration, orientation, angular velocity, angular acceleration, radius) and implements the common physics in `update`. It exposes read-only `position`, `orient` and `radius` properties.
- **`Player`** decides its angular acceleration from the pressed keys, caps its rotation speed, stops cleanly at zero, and controls the fire rate with a countdown (`can_shoot`, `reset_shot_cooldown`).
- **`Bullet`** is a small circle that flies in a straight line and disappears when it hits an asteroid.
- **`Asteroid`** is aimed at the player with a random speed and spin. Its sub-circles are rotated together in a single matrix product (`offsets @ R.T`).
- **`AsteroidScene`** owns every object. Each tick it handles inputs, detects collisions, removes objects, creates new ones, updates everything and draws the frame. Objects never remove themselves directly: they ask the scene, which removes them after all collisions have been processed.

## How it works

Time is measured in ticks. On every tick, each object updates as follows:

```
velocity += acceleration
position += velocity
angular_velocity += angular_acceleration
orientation = R(angular_velocity) @ orientation
orientation = orientation / |orientation|
```

The last step keeps the orientation vector at length 1 and corrects the floating-point drift accumulated by repeated rotations.

Two objects collide when the distance between their centers is smaller than the sum of their radii. The scene computes all pairwise distances at once with `np.triu_indices`, so each pair is checked only once.

## Notes

- Pygame's y axis points downwards, so the ship's default orientation is `(0, -1)` (up on screen).
- Red outlines around asteroids and a red line on the ship are debugging aids that show the collision radius and the facing direction.

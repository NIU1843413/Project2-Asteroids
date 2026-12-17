# Pol Pérez Navarro - NIU: 1843413
# Nicolas Gay McManus - NIU: 1843226
import game_object
import pygame
import numpy as np
import sys


class AsteroidScene:
    OUTSIDE_MARGIN = (
        100  # Manhattan distance out of bounds at which we remove elements.
    )

    def __init__(self, width: int, height: int, fps: int) -> None:
        self._width = width
        self._height = height
        self._fps = fps

        self._pause = False  # Whether the simulation should be frozen or not
        self._running = True  # If false, the game stops
        self._screen = pygame.display.set_mode((self._width, self._height))
        self._player: game_object.Player = game_object.Player(
            np.array([self._width / 2, self._height / 2])
        )
        self._objects: list[game_object.GameObject] = [self._player]
        self._to_remove: set[game_object.GameObject] = set()
        self._spawn_delay = 50  # Ticks between asteroid spawns
        self._to_next_spawn = 0  # Countdown to the next asteroid spawn
        self._score = 0
        pygame.font.init()
        self._font = pygame.font.Font(None, 36)

    def handle_inputs(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                #game_object.GameObject.Player.shooting = True
                self._player.shooting = True
            elif event.type == pygame.KEYUP and event.key == pygame.K_SPACE:
                self._player.shooting = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_LEFT:
                self._player.rotating_left = True
            elif event.type == pygame.KEYUP and event.key == pygame.K_LEFT:
                self._player.rotating_left = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_RIGHT:
                self._player.rotating_right = True
            elif event.type == pygame.KEYUP and event.key == pygame.K_RIGHT:
                self._player.rotating_right = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_p:
                self._pause = not self._pause

    def _manage_collisions(self) -> None:
        if len(self._objects) <= 1:
            return

        positions = np.stack([obj.position for obj in self._objects])
        radii = np.array([obj.radius for obj in self._objects])
        first, second = np.triu_indices(len(self._objects), k=1)
        distances = np.sqrt(np.sum((positions[first] - positions[second]) ** 2, axis=1))
        colliding = distances < radii[first] + radii[second]
        for i, j in zip(first[colliding], second[colliding]):
            a, b = self._objects[i], self._objects[j]
            a.on_collision(b, self)
            b.on_collision(a, self)

    def _cleanup(self) -> None:
        """Remove all objects that are out-of-bounds at margin distance from the screen."""
        margin = self.OUTSIDE_MARGIN
        for obj in self._objects:
            x = obj.position[0]
            y = obj.position[1]
            if x < -margin or x > self._width + margin:
                self.remove_object(obj)
            elif y < -margin or y > self._height + margin:
                self.remove_object(obj)

    def _spawn_asteroid(self) -> game_object.Asteroid:
        """Create an asteroid just outside the canvas rim, aimed at the player."""
        radius = np.random.uniform(15, 40)

        # Pick a point uniformly along the perimeter of the canvas
        perimeter = 2 * (self._width + self._height)
        d = np.random.rand() * perimeter
        if d < self._width:  # top
            pos = np.array([d, 0.0])
            normal = np.array([0.0, -1.0])
        elif d < self._width + self._height:  # right
            pos = np.array([float(self._width), d - self._width])
            normal = np.array([1.0, 0.0])
        elif d < 2 * self._width + self._height:  # bottom
            pos = np.array([d - self._width - self._height, float(self._height)])
            normal = np.array([0.0, 1.0])
        else:  # left
            pos = np.array([0.0, d - 2 * self._width - self._height])
            normal = np.array([-1.0, 0.0])

        # Push it outside the canvas so it drifts in, but stay within the
        # cleanup margin so it isn't removed immediately.
        pos = pos + normal * min(radius, self.OUTSIDE_MARGIN - 1)

        return game_object.Asteroid(pos, radius, self._player.position)  

    def remove_object(self, obj: game_object.GameObject) -> None:
        """Query an object for removal from the object list."""
        self._to_remove.add(obj)

    def _confirm_removal(self) -> None:
        """Actually perform the removal of objects and reset the queue."""
        for obj in self._to_remove:
            self._objects.remove(obj)
        self._to_remove.clear()

    def add_score(self, points: int) -> None:
        """Add points to the score."""
        self._score = self._score + points

    def is_queued(self, obj: game_object.GameObject) -> bool:
        """Whether an object is already queued for removal."""
        return obj in self._to_remove

    def game_over(self) -> None:
        """Finish the game."""
        self._running = False

    def update_state(self) -> None:
        """Update the logical state of the game."""

        # Check for collisions
        self._manage_collisions()

        # Handle elements outside the viewport
        self._cleanup()

        # Remove queued objects
        self._confirm_removal()

        # Create new objects as needed
        if not self._pause:
            if self._player.shooting and self._player.can_shoot:
                position = self._player.cannon_origin()
                velocity = self._player.orient * game_object.Bullet.VELOCITY
                self._objects.append(game_object.Bullet(position, velocity))
                self._player.reset_shot_cooldown()

            if self._to_next_spawn <= 0:
                self._objects.append(self._spawn_asteroid())
                self._to_next_spawn = self._spawn_delay
            else:
                self._to_next_spawn -= 1

        # Step the position of all elements
        if not self._pause:
            for obj in self._objects:
                obj.update()

    def render(self) -> None:
        """Draw the scene on the canvas."""
        self._screen.fill((0, 0, 0))

        for obj in self._objects:
            obj.draw(self._screen)

        text = self._font.render("Score: " + str(self._score), True, (255, 255, 255))
        self._screen.blit(text, (10, 10))

        pygame.display.flip()

    def game_loop(self) -> None:
        """Implementation of the infinite loop of the game."""
        clock = pygame.time.Clock()
        self._running = True
        while self._running:
            self.handle_inputs()
            self.update_state()
            self.render()
            dt = clock.tick(self._fps) / 1000  # seconds since last frame

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    scene = AsteroidScene(720, 480, 60)
    scene.game_loop()

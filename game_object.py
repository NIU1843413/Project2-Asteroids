# Pol Pérez Navarro - NIU: 1843413
# Nicolas Gay McManus - NIU: 1843226
import pygame
import numpy as np
from abc import ABC, abstractmethod
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
	import scene

logger = logging.getLogger(__name__)


def rotation_matrix(angle: float) -> np.ndarray:
	return np.array([[np.cos(angle),-np.sin(angle)],
					  [np.sin(angle), np.cos(angle)]])
	"""Create a 2D rotation matrix using Numpy."""



def unitary(vector: np.ndarray) -> np.ndarray:
	norm = np.linalg.norm(vector)
	if norm == 0:
		return vector
	return vector / norm
	"""Get the unitary vector with the same direction as the provided one."""


# NOTE: Don't forget to use properties to access private members of this class from
#       objects of other classes.
class GameObject(ABC):
	"""Physical object within the game's scene."""

	def __init__(
		self,
		position: np.ndarray,
		velocity: np.ndarray,
		acceleration: np.ndarray,
		orient: np.ndarray,
		angular_velocity: float,
		angular_accel: float,
		radius: float,
	) -> None:
		# EXTRA: You might want to check that the inputs are actually the types you
		# intend. Either that or pay attention to type checking.
		self._position = position
		self._velocity = velocity
		self._acceleration = acceleration
		self._orient = orient
		self._angular_velocity = angular_velocity
		self._angular_accel = angular_accel
		self._radius = radius

	@abstractmethod
	def draw(self, surface: pygame.Surface) -> None:
		"""Draw the object on the pygame canvas."""
		# This function is abstract and should not be implemented here!
		raise NotImplementedError()

	def update(self) -> None:
		self._velocity = self._velocity + self._acceleration
		self._position = self._position + self._velocity
		self._angular_velocity = self._angular_velocity + self._angular_accel
		self._orient = rotation_matrix(self._angular_velocity) @ self._orient
		self._orient = unitary(self._orient)
		"""Update the state of the object after a game engine tick."""
		
	@property
	def position(self) -> np.ndarray:
		"""Center of the object, in screen coordinates (read-only)."""
		return self._position

	@property
	def orient(self) -> np.ndarray:
		"""Unit vector the object is facing (read-only)."""
		return self._orient

	@property
	def radius(self) -> float:
		"""Radius used for drawing and collision detection (read-only)."""
		return self._radius
	@abstractmethod
	def on_collision(
		self,
		other: "GameObject",
		scene: "scene.AsteroidScene",
	) -> None:
		"""Perform updates after a collision event.

		Parameters
		----------
		other: GameObject
			Whatever other object the current one collided against.

		scene: scene.AsteroidScene
			Scene where the collision happened. It should be here for callbacks.
		"""
		# This function is abstract and should not be implemented here!
		raise NotImplementedError()


# NOTE: Don't forget to use properties to access private members of this class from
#       objects of other classes. You may also need to create setters.
class Player(GameObject):
	"""Model of a player in-game.

	The player uses a triangle-shaped spaceship placed right at the center of the scene
	which can only rotate and shoot, not move itself.
	"""

	ANGULAR_CAP = 0.1  # Maximum angular velocity we will allow on the Player
	ANGULAR_ACCEL = 0.005  # Angular acceleration when pressing directional buttons
	ANGULAR_NATURAL_DECEL = (
		ANGULAR_ACCEL / 4
	)  # Angular deceleration when releasing directional buttons
	SHOT_COOLDOWN = 6  # How many ticks should there be between shots

	def __init__(self, position: np.ndarray) -> None:
		super().__init__(
			position,
			np.array([0, 0]),
			np.array([0, 0]),
			np.array([0.0, -1.0]),  # The default orientation is upwards
			0.0,
			0.0,
			24,
		)

		# We will use these private variables to keep track of whether we are rotating
		# or shooting. Of course, this means implementing setters or getters as needed.
		self._rotating_right = False
		self._rotating_left = False
		self._shooting = False
		self._shot_countdown = 0

	@property
	def rotating_left(self) -> bool:
		return self._rotating_left

	@rotating_left.setter
	def rotating_left(self, value: bool) -> None:
		self._rotating_left = value

	@property
	def rotating_right(self) -> bool:
		return self._rotating_right

	@rotating_right.setter
	def rotating_right(self, value: bool) -> None:
		self._rotating_right = value

	@property
	def shooting(self) -> bool:
		return self._shooting

	@shooting.setter
	def shooting(self, value: bool) -> None:
		self._shooting = value

	@property
	def can_shoot(self) -> bool:
		"""True when the shot cooldown has finished."""
		return self._shot_countdown == 0

	def reset_shot_cooldown(self) -> None:
		"""Restart the cooldown right after a bullet has been fired."""
		self._shot_countdown = self.SHOT_COOLDOWN

	# --- Exercise: Player.on_collision ---
	def on_collision(self, other: GameObject, scene: "scene.AsteroidScene") -> None:
		if isinstance(other, Asteroid):
			scene.game_over()

	# --- Exercise: Player.update ---
	def update(self) -> None:
		if self._rotating_right and not self._rotating_left:
			self._angular_accel = self.ANGULAR_ACCEL
		elif self._rotating_left and not self._rotating_right:
			self._angular_accel = -self.ANGULAR_ACCEL
		elif self._rotating_right and self._rotating_left:
			self._angular_accel = 0.0
		else:
			self._angular_accel = -self.ANGULAR_NATURAL_DECEL * np.sign(self._angular_velocity)

		old_sign = np.sign(self._angular_velocity)
		super().update()

		self._angular_velocity = np.clip(self._angular_velocity, -self.ANGULAR_CAP, self.ANGULAR_CAP)

		no_keys = not self._rotating_left and not self._rotating_right
		if no_keys and np.sign(self._angular_velocity) != old_sign:
			self._angular_accel = 0.0
			self._angular_velocity = 0.0
		self._shot_countdown = max(0, self._shot_countdown - 1)
	# --- Exercise: Player.draw / cannon_origin ---
	def draw(self, surface: pygame.Surface) -> None:
		angles = [0, 2 * np.pi / 3, -2 * np.pi / 3]
		points = np.stack([self._position + self._radius * (rotation_matrix(a) @ self._orient) for a in angles])
		pygame.draw.polygon(surface, (255, 255, 255), points.tolist())
		pygame.draw.line(surface, (255, 0, 0), self._position.tolist(), self.cannon_origin().tolist())
		

	def cannon_origin(self) -> np.ndarray:
		return self._position + self._radius * self._orient
		"""Get the coordinates of the top corner of the triangle."""



class Bullet(GameObject):
	"""Model of a bullet in-game."""

	VELOCITY = 6

	def __init__(self, position: np.ndarray, velocity: np.ndarray) -> None:
		super().__init__(
			position,
			velocity,
			np.array([0, 0]),
			self.VELOCITY * unitary(velocity),
			0.0,
			0.0,
			6,
		)

	# --- Exercise: Bullet.on_collision ---
	def on_collision(self, other: GameObject, scene: "scene.AsteroidScene") -> None:
		if isinstance(other, Asteroid):
			scene.remove_object(self)

	def draw(self, surface: pygame.Surface) -> None:
		center = self._position.tolist()
		pygame.draw.circle(surface, (127, 127, 127), center, self._radius)


class Asteroid(GameObject):
	"""Model of an asteroid in-game."""

	MIN_VELOCITY = 0.1  # Minimum velocity magnitude an asteroid can have.
	MAX_VELOCITY = 1  # Maximum velocity magnitude an asteroid can have.

	MIN_ANGULAR_VELOCITY = 0.01  # Same as before but for rotation
	MAX_ANGULAR_VELOCITY = 0.1

	MAX_SUBASTEROIDS = 7  # Number of spheres the asteroid will contain. To make it
	# a bit more asteroid-looking, basically.

	# --- Exercise: Asteroid.__init__ ---
	def __init__(
		self, spawn_position: np.ndarray, radius: float, player_position: np.ndarray
	) -> None:
		direction = unitary(player_position - spawn_position)
		speed = self.MIN_VELOCITY + (self.MAX_VELOCITY - self.MIN_VELOCITY) * np.random.rand()
		velocity = speed * direction
		ang_speed = self.MIN_ANGULAR_VELOCITY + (
			self.MAX_ANGULAR_VELOCITY - self.MIN_ANGULAR_VELOCITY
		) * np.random.rand()
		sign = -1 if np.random.rand() < 0.5 else 1
		angular_velocity = sign * ang_speed

		super().__init__(
			spawn_position,
			velocity,
			np.zeros(2),
			direction,
			angular_velocity,
			0.0,
			radius,
		)
		self._subasteroids = self._init_subasteroids()

	def _init_subasteroids(self) -> np.ndarray:
		num_asteroids = np.random.randint(0, self.MAX_SUBASTEROIDS)

		if num_asteroids > 0:
			random_angles = np.random.rand(num_asteroids) * 2 * np.pi
			random_magnitudes = (
				(np.random.rand(num_asteroids) * 0.5) + 0.3
			) * self._radius
			logging.debug(f"Magnitudes: {random_magnitudes }")

			vectors = random_magnitudes * np.stack(
				[np.cos(random_angles), np.sin(random_angles)]
			)
			radii = self._radius - random_magnitudes

			asteroid_vector = np.concat([vectors, radii[None]], axis=0)
			main_asteroid_radius = random_magnitudes.max()
		else:
			asteroid_vector = np.zeros((3, 0))
			main_asteroid_radius = self._radius

		main_asteroid_row = np.array([0, 0, main_asteroid_radius])
		asteroid_vector = np.concat(
			[asteroid_vector, main_asteroid_row[:, None]], axis=1
		)

		return asteroid_vector.T

	# --- Exercise: Asteroid.on_collision ---
	def on_collision(self, other: GameObject, scene: "scene.AsteroidScene") -> None:
		if isinstance(other, Bullet):
			if not scene.is_queued(self):
				scene.remove_object(self)
				if self._radius < 25:
					scene.add_score(20)
				else:
					scene.add_score(10)

	# --- Exercise: Asteroid.update ---
	def update(self) -> None:
		R = rotation_matrix(self._angular_velocity)
		self._subasteroids[:, :2] = self._subasteroids[:, :2] @ R.T
		super().update()
		# HINT: You might want to call the update method and also ensure the subasteroids
		# get rotated properly.

	# --- Exercise: Asteroid.draw ---
	def draw(self, surface: pygame.Surface) -> None:
		centers = self._position + self._subasteroids[:, :2]
		radii = self._subasteroids[:, 2]

		for center, radius in zip(centers.tolist(), radii.tolist()):
			pygame.draw.circle(surface, (185, 152, 118), center, radius)

		pygame.draw.circle(
			surface, (255, 0, 0), self._position.tolist(), self._radius, width=1
		)
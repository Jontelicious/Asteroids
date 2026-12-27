import math
import random
import unittest
from unittest.mock import Mock, call, patch

import pygame

from asteroid import Asteroid
from circleshape import CircleShape
from constants import (
    ASTEROID_MIN_RADIUS,
    PLAYER_SHOOT_COOLDOWN_SECONDS,
    PLAYER_SHOOT_SPEED,
)
from main import process_projectile_collisions
from player import Player
from shot import Shot


class CircleShapeTests(unittest.TestCase):
    def test_base_draw_is_a_no_op(self):
        shape = CircleShape(8, 8, 3)
        screen = pygame.Surface((16, 16))
        self.assertIsNone(CircleShape.draw(shape, screen))

    def test_base_update_is_a_no_op(self):
        shape = CircleShape(8, 8, 3)
        shape.velocity = pygame.Vector2(10, -5)
        self.assertIsNone(CircleShape.update(shape, 0.5))
        self.assertEqual(shape.position, (8, 8))

    def test_overlapping_circles_collide(self):
        self.assertTrue(CircleShape(0, 0, 3).collides_with(CircleShape(4, 0, 2)))

    def test_tangent_circles_collide(self):
        self.assertTrue(CircleShape(0, 0, 3).collides_with(CircleShape(3, 4, 2)))

    def test_separated_circles_do_not_collide(self):
        self.assertFalse(CircleShape(0, 0, 3).collides_with(CircleShape(6, 0, 2)))

    def test_collision_detection_is_symmetric(self):
        first = CircleShape(3, -4, 3)
        for other in (CircleShape(7, -4, 2), CircleShape(9, -4, 2)):
            with self.subTest(position=other.position):
                self.assertEqual(first.collides_with(other), other.collides_with(first))


class SpriteTestCase(unittest.TestCase):
    def setUp(self):
        self.asteroids = pygame.sprite.Group()
        self.shots = pygame.sprite.Group()
        self.updatable = pygame.sprite.Group()
        self.drawable = pygame.sprite.Group()
        self.enterContext(
            patch.object(
                Asteroid, "containers", (self.asteroids, self.updatable, self.drawable),
                create=True,
            )
        )
        self.enterContext(
            patch.object(
                Shot, "containers", (self.shots, self.updatable, self.drawable),
                create=True,
            )
        )
        self.enterContext(
            patch.object(Player, "containers", (self.updatable, self.drawable), create=True)
        )

        self.addCleanup(random.setstate, random.getstate())
        self.split_angle = self.enterContext(
            patch("asteroid.random.uniform", return_value=30)
        )
        self.log_event = Mock()
        self.enterContext(patch("asteroid.log_event", self.log_event))
        self.enterContext(patch("main.log_event", self.log_event))


class AsteroidTests(SpriteTestCase):
    def test_asteroid_movement_uses_delta_time(self):
        asteroid = Asteroid(10, 20, ASTEROID_MIN_RADIUS)
        asteroid.velocity = pygame.Vector2(12, -8)
        asteroid.update(0.25)
        self.assertEqual(asteroid.position, (13, 18))
        asteroid.update(0.5)
        self.assertEqual(asteroid.position, (19, 14))

    def test_minimum_asteroid_is_destroyed_without_fragments(self):
        asteroid = Asteroid(10, 20, ASTEROID_MIN_RADIUS)
        asteroid.split()

        self.assertEqual(asteroid.groups(), [])
        self.assertEqual(self.asteroids.sprites(), [])
        self.split_angle.assert_not_called()
        self.log_event.assert_not_called()

    def test_larger_asteroid_creates_two_smaller_faster_fragments(self):
        asteroid = Asteroid(10, 20, 3 * ASTEROID_MIN_RADIUS)
        asteroid.velocity = pygame.Vector2(10, 0)
        asteroid.split()

        self.assertEqual(asteroid.groups(), [])
        self.split_angle.assert_called_once_with(20, 50)
        self.log_event.assert_called_once_with("asteroid_split")
        fragments = sorted(self.asteroids, key=lambda fragment: fragment.velocity.y)
        self.assertEqual(len(fragments), 2)
        for fragment, expected_y in zip(fragments, (-6, 6)):
            with self.subTest(expected_y=expected_y):
                self.assertEqual(fragment.radius, 2 * ASTEROID_MIN_RADIUS)
                self.assertEqual(fragment.position, (10, 20))
                self.assertAlmostEqual(fragment.velocity.x, 6 * math.sqrt(3))
                self.assertAlmostEqual(fragment.velocity.y, expected_y)
                self.assertCountEqual(
                    fragment.groups(), (self.asteroids, self.updatable, self.drawable),
                )


class ProjectileTests(SpriteTestCase):
    def test_projectile_movement_uses_delta_time(self):
        shot = Shot(10, 20)
        shot.velocity = pygame.Vector2(12, -8)
        shot.update(0.25)
        self.assertEqual(shot.position, (13, 18))
        shot.update(0.5)
        self.assertEqual(shot.position, (19, 14))

    def test_shooting_waits_for_cooldown(self):
        player = Player(10, 20)
        first_shot = player.shoot()
        self.assertEqual(player.cooldown, PLAYER_SHOOT_COOLDOWN_SECONDS)
        self.assertIsNone(player.shoot())
        self.assertEqual(self.shots.sprites(), [first_shot])

        keys = {
            pygame.K_w: False,
            pygame.K_s: False,
            pygame.K_a: False,
            pygame.K_d: False,
            pygame.K_SPACE: True,
        }
        half_cooldown = PLAYER_SHOOT_COOLDOWN_SECONDS / 2
        with patch("player.pygame.key.get_pressed", return_value=keys):
            player.update(half_cooldown)
            self.assertEqual(self.shots.sprites(), [first_shot])
            player.update(half_cooldown)

        self.assertEqual(len(self.shots), 2)
        self.assertEqual(player.cooldown, PLAYER_SHOOT_COOLDOWN_SECONDS)

    def test_projectile_velocity_follows_player_rotation(self):
        player = Player(10, 20)
        player.rotation = 90
        shot = player.shoot()

        self.assertEqual(shot.position, player.position)
        self.assertEqual(shot.velocity, (-PLAYER_SHOOT_SPEED, 0))


class CollisionLifecycleTests(SpriteTestCase):
    def test_two_projectiles_only_split_one_large_asteroid_once(self):
        radius = 2 * ASTEROID_MIN_RADIUS
        asteroid = Asteroid(0, 0, radius)
        first_shot = Shot(radius, 0)
        second_shot = Shot(-radius, 0)

        process_projectile_collisions(self.asteroids, self.shots)

        self.assertEqual(asteroid.groups(), [])
        self.assertEqual(first_shot.groups(), [])
        self.assertEqual(self.shots.sprites(), [second_shot])
        self.assertEqual(len(self.asteroids), 2)
        self.assertEqual(
            self.log_event.call_args_list, [call("asteroid_shot"), call("asteroid_split")]
        )

    def test_one_projectile_only_destroys_the_first_overlapping_asteroid(self):
        first = Asteroid(ASTEROID_MIN_RADIUS, 0, ASTEROID_MIN_RADIUS)
        second = Asteroid(0, 0, ASTEROID_MIN_RADIUS)
        shot = Shot(0, 0)

        process_projectile_collisions(self.asteroids, self.shots)

        self.assertEqual(first.groups(), [])
        self.assertEqual(self.asteroids.sprites(), [second])
        self.assertEqual(shot.groups(), [])
        self.log_event.assert_called_once_with("asteroid_shot")

    def test_non_colliding_sprites_remain_in_all_groups(self):
        Asteroid(0, 0, ASTEROID_MIN_RADIUS)
        Shot(0, 0)
        asteroid = Asteroid(100, 100, ASTEROID_MIN_RADIUS)
        shot = Shot(-100, -100)

        process_projectile_collisions(self.asteroids, self.shots)

        self.assertEqual(self.asteroids.sprites(), [asteroid])
        self.assertEqual(self.shots.sprites(), [shot])
        self.assertCountEqual(self.updatable.sprites(), [asteroid, shot])
        self.assertCountEqual(self.drawable.sprites(), [asteroid, shot])
        self.log_event.assert_called_once_with("asteroid_shot")

    def test_fragments_can_be_hit_starting_with_the_next_pass(self):
        Asteroid(0, 0, 2 * ASTEROID_MIN_RADIUS)
        Shot(0, 0)
        second_shot = Shot(0, 0)

        process_projectile_collisions(self.asteroids, self.shots)

        fragments = self.asteroids.sprites()
        self.assertEqual(len(fragments), 2)
        self.assertEqual(self.shots.sprites(), [second_shot])
        self.assertTrue(all(second_shot.collides_with(fragment) for fragment in fragments))

        process_projectile_collisions(self.asteroids, self.shots)

        self.assertEqual(self.asteroids.sprites(), [fragments[1]])
        self.assertEqual(second_shot.groups(), [])
        self.assertEqual(
            self.log_event.call_args_list,
            [call("asteroid_shot"), call("asteroid_split"), call("asteroid_shot")],
        )

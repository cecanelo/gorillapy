"""The computer's search, and the two versions of the flight physics."""

import random, unittest
from helper import g, GameTest


class SearchTest(GameTest):
    def test_never_aims_above_max_velocity(self):
        for limit in (3, 80):
            self.replace(g, 'MAX_VELOCITY', limit)
            for seed in range(6):
                random.seed(seed)
                skyline, (gor1, gor2) = g.makeRound()
                angle, velocity = g.chooseComputerShot(1 + seed % 2, 0, 9.8, gor1, gor2, skyline)
                self.assertTrue(1 <= velocity <= limit, 'velocity %d with a limit of %d' % (velocity, limit))

    def test_refuses_gravity_outside_the_limits(self):
        random.seed(1)
        skyline, (gor1, gor2) = g.makeRound()
        for gravity in (0, 0.05, 101, 999999):
            with self.assertRaises(ValueError):
                g.chooseComputerShot(1, 0, gravity, gor1, gor2, skyline)


class FlightTest(GameTest):
    def test_both_versions_of_the_flight_agree(self):
        """simulateThrows() (the computer's aim) must give exactly what simulateThrow() (the game's banana) gives."""
        for seed in range(20):
            random.seed(seed)
            skyline, (gor1, gor2) = g.makeRound()
            for crater in range(random.randint(0, 8)):
                g.pygame.draw.circle(skyline, g.SKY_COLOR, (random.randint(0, 639), random.randint(100, 349)), 7)
            gravity = random.choice([g.MIN_GRAVITY, 1.6, 9.8, 9.8, 24.8, g.MAX_GRAVITY])
            wind = random.randint(-15, 15)
            side = random.choice([1, 2])
            throws = [(random.randint(0, 180), random.randint(1, 300)) for i in range(40)]
            fast = g.simulateThrows(throws, side, wind, gravity, gor1, gor2, g.buildingTable(skyline))
            mask = g.makeSkyMask(skyline)
            for throw, result in zip(throws, fast):
                slow = g.simulateThrow(throw[0], throw[1], side, wind, gravity, gor1, gor2, mask)
                self.assertEqual(tuple(result), tuple(slow), 'seed %d, throw %s' % (seed, throw))


if __name__ == '__main__':
    unittest.main()

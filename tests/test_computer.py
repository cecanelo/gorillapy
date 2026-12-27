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


class AbsurdThrowTest(GameTest):
    def test_error_is_limited(self):
        most = 7.3 * g.COMPUTER_MAX_ERROR
        random.seed(1)
        for i in range(2000):
            angle, velocity = g.addAimError(45, 100, 7.3)
            self.assertLessEqual(abs(angle - 45), most + 0.5) # 0.5 for rounding to whole numbers
            self.assertLessEqual(abs(velocity - 100), most + 0.5)
        self.assertEqual(g.addAimError(45, 100, 10, 4, -4), (60, 85))
        self.assertEqual(g.addAimError(45, 100, 10, 1, -1), (55, 90)) # ordinary errors stay as they are

    def test_risky_aim_only_when_no_safer_throw_hits(self):
        s = g.COMPUTER_SEARCH
        for seed in range(12):
            random.seed(seed)
            gravity = (9.8, 1.6, 24.8)[seed % 3]
            side = random.choice([1, 2])
            wind = random.randint(-15, 15)
            skyline, (gor1, gor2) = g.makeRound()
            aim = g.chooseComputerShot(side, wind, gravity, gor1, gor2, skyline)
            if g.isSafeAim(aim[0], aim[1], gravity):
                continue
            safe = [(a, v) for a in range(s['minAngle'], s['maxAngle'] + 1, s['angleStep'])
                           for v in range(s['minVelocity'], s['maxVelocity'] + 1, s['velocityStep']) if g.isSafeAim(a, v, gravity)]
            results = g.simulateThrows(safe, side, wind, gravity, gor1, gor2, g.buildingTable(skyline))
            target = 'gorilla2' if side == 1 else 'gorilla1'
            self.assertNotIn(target, [result[0] for result in results], 'seed %d: aimed at %s' % (seed, aim))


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

"""What the screen shows, and how fast a banana flies."""

import random, types, unittest
from helper import g, pygame, GameTest, Quit


class ExplosionTest(GameTest):
    def test_a_hit_gorilla_disappears_completely(self):
        self.replace(g.time, 'sleep', lambda seconds: None) # skip the animation pauses
        for seed in range(10):
            side = 1 + seed % 2
            random.seed(seed)
            skyline, (gor1, gor2) = g.makeRound()
            angle, velocity = g.chooseComputerShot(side, 0, 9.8, gor1, gor2, skyline)
            self.canvas.blit(skyline, (0, 0))
            g.drawGorilla(self.canvas, gor1[0], gor1[1])
            g.drawGorilla(self.canvas, gor2[0], gor2[1])
            result = g.plotShot(self.canvas, skyline, angle if side == 1 else 180 - angle, velocity, side, 0, 9.8, gor1, gor2)
            if result == 'building': # some skylines need more than one throw
                continue
            self.assertEqual(result, 'gorilla2' if side == 1 else 'gorilla1')
            left, top = gor2 if side == 1 else gor1
            width, height = g.GOR_DOWN_SURF.get_size()
            remaining = sum(self.canvas.get_at((x, y))[:3] == g.GOR_COLOR
                            for x in range(left, left + width) for y in range(top, top + height))
            self.assertEqual(remaining, 0, 'seed %d: %d pixels of the gorilla are left' % (seed, remaining))


class RoundWinnerTest(GameTest):
    def test_the_player_whose_gorilla_was_not_hit_is_highlighted(self):
        def highlighted(left):
            return any(self.canvas.get_at((x, y))[:3] == g.HIGHLIGHT_COLOR for x in range(left, left + 100) for y in range(14))
        danced = []
        def dance(surface, x, y): # looks at the screen when the winner starts to dance
            danced.append((highlighted(0), highlighted(538)))
        def endGame(*args):
            raise Quit
        self.replace(g, 'showStartScreen', lambda surface: None)
        self.replace(g, 'showSettingsScreen', lambda surface: ('Ann', 'Bob', 1, 9.8, 1, None, 'p'))
        self.replace(g, 'getShot', lambda *args: (45, 50))
        self.replace(g, 'victoryDance', dance)
        self.replace(g, 'showGameOverScreen', endGame)
        for hit in ('gorilla2', 'gorilla1'):
            self.replace(g, 'plotShot', lambda *args: hit)
            with self.assertRaises(Quit):
                g.main(mute=True)
        self.assertEqual(danced, [(True, False), (False, True)])


class FlightSpeedTest(GameTest):
    def stepTimes(self, drawingTime):
        """Makes a throw on a pretend clock, where drawing takes drawingTime. Returns how long each step was shown."""
        now = [0.0]
        shown = []
        def wait(seconds):
            self.assertGreaterEqual(seconds, 0)
            now[0] += seconds
        def draw():
            wait(drawingTime)
            shown.append(now[0])
        self.replace(g, 'time', types.SimpleNamespace(sleep=wait, perf_counter=lambda: now[0]))
        self.replace(g, 'updateScreen', draw)
        random.seed(1)
        skyline, (gor1, gor2) = g.makeRound()
        g.plotShot(self.canvas, skyline, 80, 100, 1, 0, 9.8, gor1, gor2)
        steps = shown[2:12] # the first two updates are the throwing arm
        return [later - earlier for earlier, later in zip(steps, steps[1:])]

    def test_drawing_time_does_not_slow_the_banana(self):
        for drawingTime in (0.001, 0.013):
            for seconds in self.stepTimes(drawingTime):
                self.assertAlmostEqual(seconds, g.BANANA_FRAME_TIME)

    def test_very_slow_drawing_adds_no_wait(self):
        for seconds in self.stepTimes(0.05):
            self.assertAlmostEqual(seconds, 0.05)


class FullscreenTest(GameTest):
    def test_picture_is_enlarged_and_centered(self):
        realSetMode = pygame.display.set_mode
        for size in ((1366, 768), (1920, 1080), (600, 300)): # the last one is smaller than the game
            self.replace(pygame.display, 'set_mode', lambda *args: realSetMode(size))
            canvas = g.setupDisplay(True)
            random.seed(1)
            canvas.blit(g.makeRound()[0], (0, 0))
            g.updateScreen()
            expected = pygame.Surface(size)
            expected.blit(pygame.transform.scale(canvas, g.SCALED_RECT.size), g.SCALED_RECT)
            self.assertEqual(pygame.image.tostring(g.DISPLAY_SURF, 'RGB'), pygame.image.tostring(expected, 'RGB'), size)


if __name__ == '__main__':
    unittest.main()

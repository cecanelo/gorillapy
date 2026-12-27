"""Quitting during animations, and waiting for a key."""

import time, unittest
import pygame
from helper import g, GameTest, Quit, down, post, ESCAPE


class QuitTest(GameTest):
    def assertQuitsSoon(self, function, *args):
        start = time.time()
        with self.assertRaises(Quit):
            function(*args)
        self.assertLess(time.time() - start, 1)

    def test_closing_the_window_during_the_intro(self):
        post(pygame.event.Event(pygame.QUIT))
        self.assertQuitsSoon(g.showIntroScreen, self.canvas, 'A', 'B')

    def test_closing_the_window_during_the_victory_dance(self):
        post(pygame.event.Event(pygame.QUIT))
        self.assertQuitsSoon(g.victoryDance, self.canvas, 100, 100)

    def test_esc_during_the_victory_dance(self):
        self.play([[down('y')]])
        post(down(*ESCAPE))
        self.assertQuitsSoon(g.victoryDance, self.canvas, 100, 100)

    def test_game_over_screen_keeps_a_close_request(self):
        post(down('p'), pygame.event.Event(pygame.QUIT))
        self.assertQuitsSoon(g.showGameOverScreen, self.canvas, 'A', 1, 'B', 0)

    def test_game_over_screen_forgets_earlier_keys(self):
        post(down('p'))
        self.play([[down('s')]])
        self.assertFalse(g.showGameOverScreen(self.canvas, 'A', 1, 'B', 0))

    def test_waiting_for_a_key_pauses_between_checks(self):
        self.play([[], [], [down('p')]]) # the key only comes if the wait lets the clock tick
        self.assertEqual(g.waitForPlayerToPressKey(), pygame.K_p)

    def test_silent_music_takes_its_time_and_can_be_interrupted(self):
        calls = []
        start = time.time()
        seconds = g.SPEAKER.play(g.MUSIC['victory'], wait=True, whileWaiting=lambda: calls.append(1))
        self.assertGreaterEqual(time.time() - start, seconds * 0.95)
        self.assertGreater(len(calls), 1)


if __name__ == '__main__':
    unittest.main()

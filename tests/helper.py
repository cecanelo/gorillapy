"""Shared by the tests: loads the game without a window or sound, and plays pretend key presses into it."""

import os, sys, unittest

os.environ['SDL_VIDEODRIVER'] = 'dummy' # no window
os.environ['SDL_AUDIODRIVER'] = 'dummy' # no sound
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
PROJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(PROJECT, 'src'))
sys.path.insert(0, os.path.join(PROJECT, 'tools'))
import pygame
import gorillapy as g

ENTER = (pygame.K_RETURN, '\r')
BACKSPACE = (pygame.K_BACKSPACE, '\b')
ESCAPE = (pygame.K_ESCAPE, '\x1b')


class Quit(Exception):
    """Raised instead of ending the program."""

def down(key, character=None):
    """A key being pressed. key is a character such as '4', or a key code together with the character it types."""
    if character is None:
        key, character = ord(key.lower()), key
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=character)

def up(key):
    """A key being released."""
    return pygame.event.Event(pygame.KEYUP, key=ord(key.lower()), mod=0)

def post(*events):
    for event in events:
        pygame.event.post(event)

class FakeClock:
    """Stands in for the game's clock. At each tick it posts the events of the next frame, without waiting. If the
    game keeps waiting long after the last one, the test fails instead of hanging."""
    def __init__(self, frames=()):
        self.frames = list(frames)
        self.idle = 0

    def tick(self, fps=0):
        if self.frames:
            post(*self.frames.pop(0))
        else:
            self.idle += 1
            if self.idle > 200:
                raise AssertionError('the game is still waiting after the last key press')

class GameTest(unittest.TestCase):
    def setUp(self):
        self.canvas = g.setupDisplay(False)
        pygame.event.clear()
        self.replace(g, 'terminate', self.quit)
        self.replace(g, 'SPEAKER', g.Speaker(enabled=False))
        self.beeps = 0
        g.SPEAKER.beep = self.beep
        self.play([])

    def replace(self, owner, name, value):
        """Changes owner's attribute until the end of the test."""
        self.addCleanup(setattr, owner, name, getattr(owner, name))
        setattr(owner, name, value)

    def quit(self):
        raise Quit

    def beep(self):
        self.beeps += 1

    def play(self, frames):
        """Sets the events the game gets, as one list per frame."""
        self.replace(g, 'GAME_CLOCK', FakeClock(frames))

    def ask(self, allowed=None):
        return g.inputMode('', self.canvas, 0, 0, g.WHITE_COLOR, g.BLACK_COLOR, allowed=allowed)

"""Hello, and welcome to the source code of Gorillas.py. This program is meant to be very well documented so that a
novice programmer can follow along. This program was written by Al Sweigart as a companion for his free, Creative
Commons-licensed book "Invent Your Own Computer Games with Python", which is available in full at:

        http://inventwithpython.com

This is a modified version of his program, with a computer opponent, wind levels, sound and more. It comes from
https://github.com/cecanelo/gorillapy, so please ask questions about it and report problems there, not to Al Sweigart.
His original version is at https://github.com/asweigart/gorillapy

This program seeks to replicate gorillas.bas, a Qbasic program that was popular in the 1990s. By reading
through the comments, you can learn how a simple Python game with the Pygame engine is put together.

The comments will generally come _after_ the lines of code they describe.

If you like this, then check out inventwithpython.com to read the book (which has similar game projects) for free!

The Pygame documentation is pretty good, and can be found at http://www.pygame.org/docs

The game plays the original's PC speaker sounds, from the same PLAY music strings. The code that turns them into
sound is in sound.py. Run the game with --mute to turn the sound off.
"""

import argparse, pygame, sys, time, random, math
import numpy # works out many trial throws at once for the computer player (see simulateThrows())
from pygame.locals import *
try:
    from .sound import Speaker
except ImportError: # when this file is run directly, not as part of the gorillapy package
    from sound import Speaker
"""We'll import quite a few modules for this game. "pygame" has all the graphics & game-related functions that the
Pygame game engine provides. "sys" has the exit() function. "time" has the sleep() function. "random" has the randint()
function, and "math" contains the pi constant."""


"""All of the variables below in CAPS LETTERS are constants, that is, they are only supposed to be read and not
modified. (There's nothing to keep the program from modifying them, but it's just a convention programmers use.
The constants are a bit more descriptive than just using the numbers by themselves. And if you ever want to change
some value (such as the size of the explosions or the color of the gorillas), you only have to change it in one
place."""

SCR_WIDTH = 640
SCR_HEIGHT = 350
FPS = 30
GAME_CLOCK = pygame.time.Clock()
"""Here are several constants we will use in the game. The original Qbasic game had a screen size of 640x350, so we'll
use that as our screen size. We will use a single global Clock object to handle some of the timing stuff in all our
functions, and generally have FPS set to 30 (except when we want to set it to something else.

Constants are useful because you can just change the value in one place, and it will be used throughout the program.

Try experimenting with different values for these global constants."""

BUILDING_COLORS = ((173, 170, 173), (0, 170, 173), (173, 0, 0))
LIGHT_WINDOW = (255, 255, 82)
DARK_WINDOW = (82, 85, 82)
SKY_COLOR = (0, 0, 173)
GOR_COLOR = (255, 170, 82)
BAN_COLOR = (255, 255, 82)
EXPLOSION_COLOR = (255, 0, 0)
SUN_COLOR = (255, 255, 0)
DARK_RED_COLOR = (173, 0, 0)
BLACK_COLOR = (0, 0, 0)
WHITE_COLOR = (255, 255, 255)
GRAY_COLOR = (173, 170, 173)
"""Here are a bunch of colors. Pygame uses a tuple of three integers to specify a color. The integers are for the
amount of Red, Green, and Blue (in order) in the color. This is known as an RGB value.

BUILDING_COLORS will hold a tuple of these RGB tuples and represent the different colors the buildings can be."""

BUILD_EXPLOSION_SIZE = int(SCR_HEIGHT / 50)
GOR_EXPLOSION_SIZE = 30
"""BUILD_EXPLOSION_SIZE holds the size of an explosion when a banana hits a building, and GOR_EXPLOSION_SIZE is the size
when it hits a gorilla (big enough to cover the whole gorilla, as it is centered on it)."""

SUN_X = 300
SUN_Y = 10
"""The position of the sun in the sky."""

DIFFICULTIES = {
    1: {'name': 'No wind', 'startWind': (0, 0),  'windChange': 0, 'windLimit': 15, 'showWindValue': True},
    2: {'name': 'Steady',  'startWind': (5, 15), 'windChange': 0, 'windLimit': 15, 'showWindValue': True},
    3: {'name': 'Gusty',   'startWind': (5, 15), 'windChange': 2, 'windLimit': 15, 'showWindValue': True},
    4: {'name': 'Stormy',  'startWind': (5, 15), 'windChange': 4, 'windLimit': 15, 'showWindValue': True},
}
DEFAULT_DIFFICULTY = 2
"""The wind behavior of each difficulty level. Change these values to experiment with how the wind feels.
No wind: no wind at all. Steady: a wind that stays the same for the whole round. Gusty: the wind changes a little
between throws. Stormy: the wind can change a lot between throws.

startWind:     the (lowest, highest) strength of the wind at the start of a round. Its direction is picked at random.
windChange:    after each throw that doesn't end the round, a random amount from -windChange to +windChange
               (0 included) is added to the wind. 0 means the wind stays the same for the whole round. The wind
               changes direction if the amount added flips its sign.
windLimit:     the wind is clamped between -windLimit and +windLimit, however it changes.
showWindValue: whether the wind strength is shown as a number next to the wind arrow."""

COMPUTER_DEFAULT_NAME = 'PC-Kong'
COMPUTER_LEVELS = {
    1: {'name': 'Easy',   'firstThrowHitRate': 0.10, 'aimError': 12.9, 'windAimPenalty': 0.6, 'errorShrink': 0.86, 'windSetback': 0.05},
    2: {'name': 'Medium', 'firstThrowHitRate': 0.20, 'aimError': 7.3,  'windAimPenalty': 0.5, 'errorShrink': 0.80, 'windSetback': 0.08},
    3: {'name': 'Hard',   'firstThrowHitRate': 0.40, 'aimError': 3.7,  'windAimPenalty': 0.4, 'errorShrink': 0.55, 'windSetback': 0.30},
}
DEFAULT_COMPUTER_LEVEL = 2
COMPUTER_SHRINK_VARIATION = 0.15
COMPUTER_MIN_AIM_ERROR = 0.5
COMPUTER_MAX_ERROR = 1.5
COMPUTER_FULL_PENALTY_WIND = max(d['windLimit'] for d in DIFFICULTIES.values())  # the strongest wind possible
COMPUTER_TYPING_DELAY = 0.15
COMPUTER_SEARCH = {'minAngle': 10, 'maxAngle': 85, 'angleStep': 3, 'minVelocity': 4, 'maxVelocity': 300, 'velocityStep': 4}
COMPUTER_SAFE_AIM = {'minAngle': 25, 'maxAngle': 70, 'maxVelocity': 130}
"""The computer player. Before each throw it secretly tries many throws with the game's own physics, and picks one
that would hit, in the middle of a group of hitting throws. Then it spoils its aim on purpose by a random error:

aimError:               how big the error is. The angle is off by about this many degrees, and the velocity by about
                        this many percent (a bell curve, so most throws are close and a few are well off, but never
                        by more than COMPUTER_MAX_ERROR times as much).
firstThrowHitRate:      how often the level should hit with its first throw of a round when there is no wind.
                        aimError is worked out from it: after changing a rate, run  python3 tools/calibrate_computer.py
                        and copy the aimError values it prints into the table above.
windAimPenalty:         how much a wind spoils the first throw of a round, when the computer has to guess how far the
                        wind will push the banana. The first throw's error is aimError times (1 + windAimPenalty x the
                        wind's strength / COMPUTER_FULL_PENALTY_WIND): with 0.5, the strongest wind makes the first
                        error 50% bigger, and no wind changes nothing. After the first throw the computer has seen
                        where its banana landed, so the penalty no longer applies.
errorShrink:            how fast the level homes in: after each miss in a round, the error is multiplied by a random
                        number around this value, so the pace differs from round to round. Closer to 1 means it
                        learns more slowly. The error goes back to full size when a new round starts.
windSetback:            how much a change of wind sets the level back. Before each throw, the error grows by this much
                        for every unit the wind changed since the computer's last throw (0.10 and a change of 3 make
                        the error 30% bigger), as if its earlier corrections no longer worked. The wind only changes
                        in Gusty and Stormy wind, so this makes those harder, even for the Hard computer.
COMPUTER_SHRINK_VARIATION: how much the homing-in pace varies: each miss uses a shrink picked evenly between
                        errorShrink minus and plus this value.
COMPUTER_MIN_AIM_ERROR: the error never gets smaller than this, so even Hard can always miss. After the first throw
                        it also never grows bigger than the level's aimError.
COMPUTER_MAX_ERROR:     the most a single throw can be off, as a multiple of the current error: with 1.5 and an error of 10,
                        the angle is never off by more than 15 degrees, nor the velocity by more than 15 percent. It
                        keeps the computer from making absurd throws. After changing it, work out aimError again.
COMPUTER_FULL_PENALTY_WIND: the wind strength that gives the full windAimPenalty: the strongest wind any wind level allows.

windAimPenalty, errorShrink, windSetback and COMPUTER_SHRINK_VARIATION don't change the first throw with no wind,
so changing them needs no new aimError. To see how they change the game, run  python3 tools/simulate_games.py --quick  (computer against
computer, for every level and wind difficulty).
COMPUTER_TYPING_DELAY:  the seconds between the computer's key presses as it types its angle and velocity.
COMPUTER_SEARCH:        the angles (in degrees) and velocities the computer tries, and the steps between them. Smaller
                        steps search more finely but take longer. Velocities above MAX_VELOCITY are never tried.
COMPUTER_SAFE_AIM:      the angles and velocities the computer prefers. Very flat, very steep and very fast throws can
                        hit too, but a small error makes them land far away, so it only aims outside these limits
                        when none of the throws it tried inside them hits. maxVelocity is for Earth's gravity, and goes
                        up and down with the gravity of the game (see isSafeAim()). After changing these, work out
                        aimError again."""

RANDOM_LEVEL = 'random'
"""What the settings screen gives for the computer level or the wind when the player chooses Random. It isn't in the
tables above, because it isn't a level of its own: pickLevel() turns it into one of them at the start of each game."""

MAX_VELOCITY = 300
"""The fastest velocity a player can type. A bigger number is refused with a beep, and the computer never aims or
throws faster either."""

MAX_ANGLE = 360
"""The biggest angle a player can type, as in the original game. A bigger number is refused with a beep."""

MIN_GRAVITY = 0.1
MAX_GRAVITY = 100
"""The weakest and strongest gravity the settings screen accepts. The computer's search needs more memory the stronger
the gravity is (a gravity of 100000 takes more than 2 GB), so chooseComputerShot() refuses anything outside them too."""

BANANA_FRAME_TIME = 0.02
"""How many seconds each step of a banana's flight stays on the screen, as in the original game. A smaller number makes
bananas fly faster, but they still land in the same place. The time it takes to draw the step is part of it, so
bananas fly at the same speed on big and small screens (unless drawing alone takes longer than this)."""

OUT_OF_BOUNDS_TEXT = 'Out of bounds!'
OUT_OF_BOUNDS_PAUSE = 1.0
"""The message shown when a banana goes out past a side edge while it is too high to be seen, and how many seconds it
stays before the next turn. When the player can see the banana leave, there is no message."""

SHOW_BANANA_ARROW = True
"""When True, a small arrow at the edge of the screen follows a banana that is out of sight but still in play: above
the top, or past a side edge when the wind will blow it back. The arrow is only a drawing: nothing can hit it."""

SHOW_SHOT_VALUES = True
"""When True, the angle and velocity a player typed stay on screen while the banana flies, until the next turn
starts. When False they are erased before the throw, as in the original game. They are only text on the screen, so
the banana can't hit them: collisions are checked on the skyline surface, which has no text on it."""

BLOCK_LINE_OF_SIGHT = True
"""When True, every round's skyline has buildings between the gorillas, so there is no straight line from one to the
other and a fast, flat throw can't hit. A skyline that leaves a clear line is thrown away and a new one is made (about
1 skyline in 5). Only the new skyline is checked: explosions during the round can still open a path. Fast throws that
curve just over the top of a building can still hit on some skylines. When False, every skyline is used, as in the
original game."""

SOUND_VOLUME = 0.2
"""How loud the sound is, from 0 (silent) to 1 (the loudest). Square waves are harsh, so 0.2 is a moderate level."""

MUSIC = {
    'startTune':   'MBT160O1L8CDEDCDL4ECC',
    'introDance':  ['t120o1l16b9n0baan0bn0bn0baaan0b9n0baan0b',
                    'o2l16e-9n0e-d-d-n0e-n0e-n0e-d-d-d-n0e-9n0e-d-d-n0e-',
                    'o2l16g-9n0g-een0g-n0g-n0g-eeen0g-9n0g-een0g-',
                    'o2l16b9n0baan0g-n0g-n0g-eeen0o1b9n0baan0b'],
    'introRiff':   'T160O0L32EFGEFDC',
    'throw':       'MBo0L32A-L64CL16BL64A+',
    'buildingHit': 'MBO0L32EFGEFDC',
    'gorillaHit':  'MBO0L16EFGEFDC',
    'victory':     'MFO0L32EFGEFDC',
}
"""The original game's PLAY music strings, copied exactly from GORILLA.BAS. See sound.py for what the letters mean.
Strings that don't set a tempo use the last tempo set, as in QBasic: the start tune sets 160 for the whole game."""

pygame.mixer.pre_init(44100, -16, 1, 512)
"""This must come before pygame.init(). A small buffer (512 samples) makes sounds start without a noticeable delay."""
pygame.init()
GAME_FONT = pygame.font.SysFont(None, 20)
"""The pygame.init() function needs to be called before calling any of the Pygame functions.
We will use the default system font at a size of 20 points."""

DISPLAY_SURF = None
"""The real window, or in fullscreen the whole monitor at its own resolution. It is set up by setupDisplay()."""
GAME_CANVAS = None
"""The 640x350 surface the whole game is drawn on. In a window this is the window itself. In fullscreen it is a
separate surface that updateScreen() enlarges onto DISPLAY_SURF."""
SCALED_RECT = None
"""Where the enlarged GAME_CANVAS goes on DISPLAY_SURF in fullscreen, or None in a window."""

SPEAKER = Speaker(enabled=False)
"""Plays the game's sounds. main() replaces it with one that makes sound, unless the game was started with --mute.
A silent speaker still takes the same time to "play" music, so the animations keep their pace."""

# orientation of the banana:
RIGHT = 0
UP = 1
LEFT = 2
DOWN = 3
"""Some constants for the direction the banana (or anything else) faces."""

# gorilla arms drawing types
BOTH_ARMS_DOWN = 0
LEFT_ARM_UP = 1
RIGHT_ARM_UP = 2
"""Some constants for which of the three gorilla sprites to use: both arms down, left arm up, or right arm up."""


"""The following multiline strings are used with the makeSurfaceFromASCII() function. It's basically a way of
generating Surfaces other than using the drawing functions or including graphic files along with this .py file.

Try experimenting by changing the strings. The first and last line are ignored (so you don't have to deal with
indentation issues in the string)."""

STAR_ASCII = """


   XX  XX
    XXXX
  XXXXXXXX
    XXXX
   XX  XX
"""

GOR_DOWN_ASCII = """

          XXXXXXXX
          XXXXXXXX
         XX      XX
         XXXXXXXXXX
         XXX  X  XX
          XXXXXXXX
          XXXXXXXX
           XXXXXX
      XXXXXXXXXXXXXXXX
   XXXXXXXXXXXXXXXXXXXXXX
  XXXXXXXXXXXX XXXXXXXXXXX
 XXXXXXXXXXXXX XXXXXXXXXXXX
 XXXXXXXXXXXX X XXXXXXXXXXX
XXXXX XXXXXX XXX XXXXX XXXXX
XXXXX XXX   XXXXX   XX XXXXX
XXXXX   XXXXXXXXXXXX   XXXXX
 XXXXX  XXXXXXXXXXXX  XXXXX
 XXXXX  XXXXXXXXXXXX  XXXXX
  XXXXX XXXXXXXXXXXX XXXXX
   XXXXXXXXXXXXXXXXXXXXXX
       XXXXXXXXXXXXX
     XXXXXX     XXXXXX
     XXXXX       XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
     XXXXX       XXXXX
"""

GOR_LEFT_ASCII = """
   XXXXX
  XXXXX   XXXXXXXX
 XXXXX    XXXXXXXX
 XXXXX   XX      XX
XXXXX    XXXXXXXXXX
XXXXX    XXX  X  XX
XXXXX     XXXXXXXX
 XXXXX    XXXXXXXX
 XXXXX     XXXXXX
  XXXXXXXXXXXXXXXXXXXX
   XXXXXXXXXXXXXXXXXXXXXX
      XXXXXXXX XXXXXXXXXXX
      XXXXXXXX XXXXXXXXXXXX
      XXXXXXX X XXXXXXXXXXX
      XXXXXX XXX XXXXX XXXXX
      XXX   XXXXX   XX XXXXX
        XXXXXXXXXXXX   XXXXX
        XXXXXXXXXXXX  XXXXX
        XXXXXXXXXXXX  XXXXX
        XXXXXXXXXXXX XXXXX
       XXXXXXXXXXXXXXXXXX
       XXXXXXXXXXXXX
     XXXXXX     XXXXXX
     XXXXX       XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
     XXXXX       XXXXX
"""

GOR_RIGHT_ASCII = """
                    XXXXX
          XXXXXXXX   XXXXX
          XXXXXXXX    XXXXX
         XX      XX   XXXXX
         XXXXXXXXXX    XXXXX
         XXX  X  XX    XXXXX
          XXXXXXXX     XXXXX
          XXXXXXXX    XXXXX
           XXXXXX     XXXXX
      XXXXXXXXXXXXXXXXXXXX
   XXXXXXXXXXXXXXXXXXXXXX
  XXXXXXXXXXXX XXXXXXX
 XXXXXXXXXXXXX XXXXXXX
 XXXXXXXXXXXX X XXXXXX
XXXXX XXXXXX XXX XXXXX
XXXXX XXX   XXXXX   XX
XXXXX   XXXXXXXXXXXX
 XXXXX  XXXXXXXXXXXX
 XXXXX  XXXXXXXXXXXX
  XXXXX XXXXXXXXXXXX
   XXXXXXXXXXXXXXXXX
       XXXXXXXXXXXXX
     XXXXXX     XXXXXX
     XXXXX       XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
    XXXXX         XXXXX
     XXXXX       XXXXX
"""

BAN_RIGHT_ASCII = """
     XX
    XXX
   XXX
   XXX
   XXX
   XXX
   XXX
    XXX
     XX
"""

BAN_LEFT_ASCII = """
XX
XXX
 XXX
 XXX
 XXX
 XXX
 XXX
XXX
XX
"""

BAN_UP_ASCII = """
XX     XX
XXXXXXXXX
 XXXXXXX
  XXXXX
"""

BAN_DOWN_ASCII = """
  XXXXX
 XXXXXXX
XXXXXXXXX
XX     XX
"""

SUN_NORMAL_ASCII = """
                    X
                    X
            X       X       X
             X      X      X
             X      X      X
     X        X     X     X        X
      X        X XXXXXXX X        X
       XX      XXXXXXXXXXX      XX
         X  XXXXXXXXXXXXXXXXX  X
          XXXXXXXXXXXXXXXXXXXXX
  X       XXXXXXXXXXXXXXXXXXXXX       X
   XXXX  XXXXXXXXXXXXXXXXXXXXXXX  XXXX
       XXXXXXXXXX XXXXX XXXXXXXXXX
        XXXXXXXX   XXX   XXXXXXXX
        XXXXXXXXX XXXXX XXXXXXXXX
XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
        XXXXXXXXXXXXXXXXXXXXXXXXX
        XXXXXXXXXXXXXXXXXXXXXXXXX
       XXXXXX XXXXXXXXXXXXX XXXXXX
   XXXX  XXXXX  XXXXXXXXX  XXXXX  XXXX
  X       XXXXXX  XXXXX  XXXXXX       X
          XXXXXXXX     XXXXXXXX
         X  XXXXXXXXXXXXXXXXX  X
       XX      XXXXXXXXXXX      XX
      X        X XXXXXXX X        X
     X        X     X     X        X
             X      X      X
             X      X      X
            X       X       X
                    X
                    X
"""

SUN_SHOCKED_ASCII = """
                    X
                    X
            X       X       X
             X      X      X
             X      X      X
     X        X     X     X        X
      X        X XXXXXXX X        X
       XX      XXXXXXXXXXX      XX
         X  XXXXXXXXXXXXXXXXX  X
          XXXXXXXXXXXXXXXXXXXXX
  X       XXXXXXXXXXXXXXXXXXXXX       X
   XXXX  XXXXXXXXXXXXXXXXXXXXXXX  XXXX
       XXXXXXXXXX XXXXX XXXXXXXXXX
        XXXXXXXX   XXX   XXXXXXXX
        XXXXXXXXX XXXXX XXXXXXXXX
XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
        XXXXXXXXXXXXXXXXXXXXXXXXX
        XXXXXXXXXXXXXXXXXXXXXXXXX
       XXXXXXXXXXXXXXXXXXXXXXXXXXX
   XXXX  XXXXXXXXX     XXXXXXXXX  XXXX
  X       XXXXXXX       XXXXXXX       X
          XXXXXXX       XXXXXXX
         X  XXXXXX     XXXXXX  X
       XX      XXXXXXXXXXX      XX
      X        X XXXXXXX X        X
     X        X     X     X        X
             X      X      X
             X      X      X
            X       X       X
                    X
                    X
"""

def terminate():
    """Calls both the pygame.quit() and sys.exit() functions, to end the program. (I found that not calling
    pygame.quit() before sys.exit() can mess up IDLE sometimes."""
    pygame.quit()
    sys.exit()

def waitingEvents():
    """Gives the waiting events one at a time, so a loop that stops early leaves the rest for whoever reads events
    next. (pygame.event.get() takes them all at once, and the ones not looked at would be lost.)"""
    while True:
        event = pygame.event.poll()
        if event.type == NOEVENT:
            return
        yield event

def confirmQuit():
    """Called when the player presses Esc. Asks whether to quit, in a box in the middle of the screen. Y ends the
    program. N, or Esc again, puts the screen back as it was and returns, so the game goes on. Other keys are ignored.
    Closing the window quits without asking."""
    before = GAME_CANVAS.copy()
    box = pygame.Rect(0, 0, 220, 64)
    box.center = (SCR_WIDTH // 2, SCR_HEIGHT // 2)
    pygame.draw.rect(GAME_CANVAS, BLACK_COLOR, box)
    pygame.draw.rect(GAME_CANVAS, WHITE_COLOR, box, 1)
    drawText('Do you want to quit?', GAME_CANVAS, box.centerx, box.top + 14, WHITE_COLOR, BLACK_COLOR, pos='center')
    drawText('Y = Yes     N = No', GAME_CANVAS, box.centerx, box.top + 36, GRAY_COLOR, BLACK_COLOR, pos='center')
    updateScreen()
    while True:
        for event in waitingEvents():
            if event.type == QUIT or (event.type == KEYDOWN and event.key == K_y):
                terminate()
            if event.type == KEYDOWN and event.key in (K_n, K_ESCAPE):
                GAME_CANVAS.blit(before, (0, 0))
                updateScreen()
                return
        GAME_CLOCK.tick(FPS)

def makeSurfaceFromASCII(ascii, fgColor=(255,255,255), bgColor=(0,0,0)):
    """Returns a new pygame.Surface object that has the image drawn on it as specified by the ascii parameter.
    The first and last line in ascii are ignored. Otherwise, any X in ascii marks a pixel with the foreground color
    and any other letter marks a pixel of the background color. The Surface object has a width of the widest line
    in the ascii string, and is always rectangular."""

    """Try experimenting with this function so that you can specify more than two colors. (Pass a dict of
    ascii letters and RGB tuples, say."""
    ascii = ascii.split('\n')[1:-1]
    width = max([len(x) for x in ascii])
    height = len(ascii)
    surf = pygame.Surface((width, height))
    surf.fill(bgColor)

    pArr = pygame.PixelArray(surf)
    for y in range(height):
        for x in range(len(ascii[y])):
            if ascii[y][x] == 'X':
                pArr[x][y] = fgColor
    return surf

GOR_DOWN_SURF    = makeSurfaceFromASCII(GOR_DOWN_ASCII,    GOR_COLOR,      SKY_COLOR)
GOR_LEFT_SURF    = makeSurfaceFromASCII(GOR_LEFT_ASCII,    GOR_COLOR,      SKY_COLOR)
GOR_RIGHT_SURF   = makeSurfaceFromASCII(GOR_RIGHT_ASCII,   GOR_COLOR,      SKY_COLOR)
BAN_RIGHT_SURF   = makeSurfaceFromASCII(BAN_RIGHT_ASCII,   BAN_COLOR,      SKY_COLOR)
BAN_LEFT_SURF    = makeSurfaceFromASCII(BAN_LEFT_ASCII,    BAN_COLOR,      SKY_COLOR)
BAN_UP_SURF      = makeSurfaceFromASCII(BAN_UP_ASCII,      BAN_COLOR,      SKY_COLOR)
BAN_DOWN_SURF    = makeSurfaceFromASCII(BAN_DOWN_ASCII,    BAN_COLOR,      SKY_COLOR)
SUN_NORMAL_SURF  = makeSurfaceFromASCII(SUN_NORMAL_ASCII,  SUN_COLOR,      SKY_COLOR)
SUN_SHOCKED_SURF = makeSurfaceFromASCII(SUN_SHOCKED_ASCII, SUN_COLOR,      SKY_COLOR)
STAR_SURF        = makeSurfaceFromASCII(STAR_ASCII,        DARK_RED_COLOR, BLACK_COLOR)

assert GOR_DOWN_SURF.get_size() == GOR_LEFT_SURF.get_size() == GOR_RIGHT_SURF.get_size()
"""Create the pygame.Surface objects from the ASCII strings."""

sunRect = pygame.Rect(SUN_X, SUN_Y, SUN_NORMAL_SURF.get_width(), SUN_NORMAL_SURF.get_height())
"""sunRect will be a global value so we'll always know where the sun is."""

def drawText(text, surfObj, x, y, fgcol, bgcol, pos='left'):
    """A generic function to draw a string to a pygame.Surface object at a certain x,y location. This returns
    a pygame.Rect object which describes the area the string was drawn on.

    If the pos parameter is "left", then the x,y parameter specifies the top left corner of the text rectangle.
    If the pos parameter is "center", then the x,y parameter specifies the middle top point of the text rectangle."""

    textobj = GAME_FONT.render(text, False, fgcol, bgcol) # creates the text in memory (it's not on a surface yet).
    # Anti-aliasing is off (False), so letters have hard pixel edges that stay crisp when fullscreen enlarges them.
    textrect = textobj.get_rect()

    if pos == 'left':
        textrect.topleft = (x, y)
    elif pos == 'center':
        textrect.midtop = (x, y)
    surfObj.blit(textobj, textrect) # draws the text onto the surface
    """Remember that the text will only appear on the screen if you pass the game canvas surface returned from
    the call to setupDisplay(), and only after updateScreen() is called."""
    return textrect

NUMBER_PAD = {K_KP0: '0', K_KP1: '1', K_KP2: '2', K_KP3: '3', K_KP4: '4', K_KP5: '5', K_KP6: '6', K_KP7: '7',
              K_KP8: '8', K_KP9: '9', K_KP_PERIOD: '.'}
"""What the number pad's keys type. They do so even when NumLock is off (the original game turned NumLock on)."""

def inputMode(prompt, screenSurf, x, y, fgcol, bgcol, maxlen=12, allowed=None, pos='left', cursor='_', cursorBlink=False):
    """Takes control of the program when called. This function displays a prompt on the screen (the "prompt" string)
    parameter) on the screenSurf surface at the x, y coordinates. The text is in the fgcol color with a bgcol color
    background. You can optionally specify maxlen for a maximum length of the user's response. "allowed" is a string
    of allowed characters (if the player can only type numbers, say) and ignores all other keystrokes. The "pos"
    parameter can either be the string "left" (where the x, y coordinates refer to the top left corner of the text
    box) or "center" (where the x, y coordinates refer to the top center of the text box).

    "cursor" is an optional character that is used for a cursor to show where the next letter will go. If "cursorBlink"
    is True, then this cursor character will blink on and off.

    The returned value is a string of what the player typed in. Esc asks whether to quit (see confirmQuit()); if the
    player says no, what was typed so far is kept.

    Keys count when they are pressed, not when they are released, so fast typing keeps its order. Keys pressed after
    Enter are left waiting for the next question.

    Note that the player can only press Backspace to delete characters, they cannot use the arrow keys to move the
    cursor."""
    inputText = ''
    """inputText will store the text of what the player has typed in so far."""
    done = False
    cursorTimestamp = time.time()
    cursorShow = cursor
    textrect = drawText(prompt + cursorShow, screenSurf, x, y, fgcol, bgcol, pos)
    """textrect is where the text goes. Backspace needs it, and could be pressed before the loop first draws the text."""
    while not done:
        """We will keep looping until the player has pressed the Enter key."""

        if cursor and cursorBlink and time.time() - 1.0 > cursorTimestamp:
            if cursorShow == cursor:
                cursorShow = '   '
            else:
                cursorShow = cursor
            cursorTimestamp = time.time()

        for event in waitingEvents():
            if event.type == QUIT:
                terminate()
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    confirmQuit()
                elif event.key in (K_RETURN, K_KP_ENTER):
                    done = True
                    if cursorShow:
                        cursorShow = '   '
                    break
                elif event.key == K_BACKSPACE:
                    if len(inputText):
                        drawText(prompt + inputText + cursorShow, screenSurf, textrect.left, textrect.top, bgcol, bgcol, 'left')
                        inputText = inputText[:-1]
                else:
                    if event.key in NUMBER_PAD:
                        character = NUMBER_PAD[event.key]
                    else:
                        character = event.unicode # what the key types on this keyboard, with Shift and Caps Lock applied
                    if not character or not character.isprintable():
                        continue # keys that don't type a character, such as Shift or the arrows, are ignored
                    if len(inputText) >= maxlen or (allowed is not None and character not in allowed):
                        SPEAKER.beep() # the key can't be typed here, so beep like the original game did
                        continue
                    inputText += character

        textrect = drawText(prompt + cursorShow, screenSurf, x, y, fgcol, bgcol, pos)
        drawText(prompt + inputText + cursorShow, screenSurf, textrect.left, textrect.top, fgcol, bgcol, 'left')
        updateScreen()
        GAME_CLOCK.tick(FPS)
    return inputText

def nextBananaShape(orient):
    """Returns the next banana shape in the sequence of 0, 1, 2, 3, then 0 again. (These correspond to the RIGHT, UP,
    LEFT, and DOWN variables."""
    if orient + 1 == 4:
        return 0
    else:
        return orient + 1

def drawBanana(screenSurf, orient, x, y):
    """Draws the banana shape to the screenSurf surface with its top left corner at the x y coordinate provided.
    "orient" is one of the RIGHT, UP, LEFT, or DOWN values (which are the integers 0 to 3 respectively)"""
    if orient == DOWN:
        screenSurf.blit(BAN_DOWN_SURF, (x, y))
    elif orient == UP:
        screenSurf.blit(BAN_UP_SURF, (x, y))
    elif orient == LEFT:
        screenSurf.blit(BAN_LEFT_SURF, (x, y))
    elif orient == RIGHT:
        screenSurf.blit(BAN_RIGHT_SURF, (x, y))


def drawBananaArrow(screenSurf, bananaRect):
    """If the banana is completely off the screen, draws a small arrow at the nearest point of the edge, pointing
    towards it (diagonally in a corner). Returns the pygame.Rect the arrow covers, so it can be erased, or None if
    the banana can be seen. This function does not call updateScreen()"""
    screenRect = pygame.Rect(0, 0, SCR_WIDTH, SCR_HEIGHT)
    if bananaRect.colliderect(screenRect):
        return None
    # Which way the banana is: -1 is left or up, 1 is right or down, and 0 is level with the screen.
    dirX = -1 if bananaRect.right <= 0 else (1 if bananaRect.left >= SCR_WIDTH else 0)
    dirY = -1 if bananaRect.bottom <= 0 else (1 if bananaRect.top >= SCR_HEIGHT else 0)
    arrowRect = pygame.Rect(0, 0, 11 if dirX == 0 else 7, 11 if dirY == 0 else 7)
    arrowRect.center = bananaRect.center
    arrowRect.clamp_ip(screenRect.inflate(-4, -4)) # 2 pixels in from the edge
    left, top, right, bottom = arrowRect.left, arrowRect.top, arrowRect.right - 1, arrowRect.bottom - 1
    if dirX == 0:
        tip, base = (top, bottom) if dirY < 0 else (bottom, top)
        points = [(left, base), (right, base), (arrowRect.centerx, tip)]
    elif dirY == 0:
        tip, base = (left, right) if dirX < 0 else (right, left)
        points = [(base, top), (base, bottom), (tip, arrowRect.centery)]
    else:
        # A corner: the arrow is the half of its square nearest the corner.
        cornerX, farX = (left, right) if dirX < 0 else (right, left)
        cornerY, farY = (top, bottom) if dirY < 0 else (bottom, top)
        points = [(cornerX, cornerY), (farX, cornerY), (cornerX, farY)]
    pygame.draw.polygon(screenSurf, BAN_COLOR, points)
    return arrowRect

def drawSun(screenSurf, shocked=False):
    """Draws the sun sprite onto the screenSurf surface. If shocked is True, then use the shocked-looking face,
    otherwise use the normal smiley face. This function does not call updateScreen()"""
    if shocked:
        screenSurf.blit(SUN_SHOCKED_SURF, (SUN_X, SUN_Y))
    else:
        screenSurf.blit(SUN_NORMAL_SURF, (SUN_X, SUN_Y))


def drawGorilla(screenSurf, x, y, arms=BOTH_ARMS_DOWN):
    """Draws the gorilla sprite onto the screenSurf surface at a specific x, y coordinate. The x,y coordinate
    is for the top left corner of the gorilla sprite. Note that all three gorilla surfaces are the same size."""

    if arms == BOTH_ARMS_DOWN:
        gorSurf = GOR_DOWN_SURF
    elif arms == LEFT_ARM_UP:
        gorSurf = GOR_LEFT_SURF
    elif arms == RIGHT_ARM_UP:
        gorSurf = GOR_RIGHT_SURF
    """Above we choose which surface object we will use to draw the gorilla, depending on the "arms" parameter.
    The call to screenSurf.blit() will draw the surface onto the screen (but it won't show up on the screen until
    updateScreen() is called."""

    screenSurf.blit(gorSurf, (x, y))

def makeCityScape():
    """This function creates and returns a new cityscape of various buildings on a pygame.Surface object and returns
    this surface object."""

    screenSurf = pygame.Surface((SCR_WIDTH, SCR_HEIGHT)) # first make the new surface the same size of the screen.
    screenSurf.fill(SKY_COLOR) # fill in the surface with the background sky color

    """We will choose an upward, downward, hill or valley shape for the slope of the buildings.
    Half of the time we will choose the hill shape, while the remaining three each have a 1/6 chance of
    being choosen. The slope also determines the height of the first building, which is stored in newHeight."""
    slope = random.randint(1, 6)
    if slope == 1:
        slope = 'upward'
        newHeight = 15
    elif slope == 2:
        slope = 'downward'
        newHeight = 130
    elif slope >= 3 and slope <= 5:
        slope = 'hill'
        newHeight = 15
    else:
        slope = 'valley'
        newHeight = 130

    bottomLine = 335 # the bottom line of the buildings. We want some space for the wind arrow to go
    heightInc = 10 # a baseline for how much buildings grow or shrink compared to the last building
    defBuildWidth = 37 # default building width, also judges how wide buildings can be
    randomHeightDiff = 120 # about how much buildings grow or shrink
    windowWidth = 4 # the width of each window in pixels
    windowHeight = 7 # the height of each window in pixels
    windowSpacingX = 10 # how many pixels apart each window's left edge is
    windowSpacingY = 15 # how many pixels apart each window's top edge is
    gHeight = 25 # (I'm not sure what this suppoes to be in the original Qbasic code, but I copied it anyway)
    # (There also was a maxHeight variable in the original Qbasic, but I don't think it did anything so I left it out.)

    buildingCoords = [] # a list of (left, top) coords of each building, left to right

    x = 2 # x refers to the top left corner of the current building being drawn

    while x < SCR_WIDTH - heightInc:
        # In this loop we keep drawing new buildings until we run out of space on the screen.

        # First the slope type determines if the building should grow or shrink.
        if slope == 'upward':
            newHeight += heightInc
        elif slope == 'downward':
            newHeight -= heightInc
        elif slope == 'hill':
            if x > SCR_WIDTH / 2:
                newHeight -= (2 * heightInc)
                # For hill slopes, buildings shrink on the right half of the screen...
            else:
                newHeight += (2 * heightInc)
                # ...and grow on the left half.
        else:
            if x > SCR_WIDTH / 2:
                newHeight += (2 * heightInc)
                # For valley slopes, buildings grow on the right half of the screen...
            else:
                newHeight -= (2 * heightInc)
                # ...and shrink on the left half.

        # Get the new building's width.
        buildWidth = defBuildWidth + random.randint(0, defBuildWidth)
        if buildWidth + x > SCR_WIDTH:
            buildWidth = SCR_WIDTH - x -2

        # Get the new building's height
        buildHeight = random.randint(heightInc, randomHeightDiff) + newHeight

        # Check if the height is too low.
        if buildHeight < heightInc:
            buildHeight = heightInc

        # Check if the height is too high.
        if bottomLine - buildHeight <= gHeight:
            buildHeight = gHeight

        # Randomly select one of the building colors.
        buildingColor = BUILDING_COLORS[random.randint(0, len(BUILDING_COLORS)-1)]

        # Draw the building
        pygame.draw.rect(screenSurf, buildingColor, (x+1, bottomLine - (buildHeight+1), buildWidth-1, buildHeight-1))

        buildingCoords.append( (x, bottomLine - buildHeight) )

        # Draw the windows
        for winx in range(3, buildWidth - windowSpacingX + windowWidth, windowSpacingX):
            for winy in range(3, buildHeight - windowSpacingY, windowSpacingY):
                if random.randint(1, 4) == 1:
                    winColor = DARK_WINDOW
                else:
                    winColor = LIGHT_WINDOW
                pygame.draw.rect(screenSurf, winColor, (x + 1 + winx, (bottomLine - buildHeight) + 1 + winy, windowWidth, windowHeight))

        x += buildWidth

    # We want to return both the surface object we've drawn the buildings on, and the coordinates of each building.
    return screenSurf, buildingCoords

def placeGorillas(buildCoords):
    """Using the buildingCoords value returned from makeCityScape(), we want to place the gorillas on the left and right
    side of the screen on the second or third building from the edge."""

    gorPos = [] # item 0 is for (left, top) of player one, item 1 is for player two.
    xAdj = int(GOR_DOWN_SURF.get_rect().width / 2)
    yAdj = GOR_DOWN_SURF.get_rect().height

    for i in range(0,2): # place first and then second player

        # place gorillas on second or third building from the edge.
        if i == 0:
            buildNum = random.randint(1,2)
        else:
            buildNum = random.randint(len(buildCoords)-3, len(buildCoords)-2)

        buildWidth = buildCoords[buildNum + 1][0] - buildCoords[buildNum][0]
        gorPos.append( (buildCoords[buildNum][0] + int(buildWidth / 2) - xAdj, buildCoords[buildNum][1] - yAdj - 1) )

    # The format of the gorPos list is [(p1 x, p1 y), (p2 x, p2 y)]
    return gorPos

def gorillaPoints(gor):
    """Returns nine points on a gorilla whose top left corner is gor: its four corners, the middles of its four
    sides, and its center."""
    width, height = GOR_DOWN_SURF.get_size()
    return [(gor[0] + dx, gor[1] + dy) for dx in (0, width // 2, width - 1) for dy in (0, height // 2, height - 1)]

def hasLineOfSight(skylineSurf, gor1, gor2):
    """Returns True if a straight line from one gorilla to the other misses every building. It tries the lines between
    nine points on each gorilla (see gorillaPoints()), and walks along each line one pixel at a time, checking that
    every pixel is sky."""
    skyMask = makeSkyMask(skylineSurf)
    for start in gorillaPoints(gor1):
        for end in gorillaPoints(gor2):
            steps = max(abs(end[0] - start[0]), abs(end[1] - start[1]))
            clear = True
            for i in range(1, steps):
                x = round(start[0] + (end[0] - start[0]) * i / steps)
                y = round(start[1] + (end[1] - start[1]) * i / steps)
                if not skyMask.get_at((x, y)): # a building is in the way
                    clear = False
                    break
            if clear:
                return True
    return False

def makeRound():
    """Makes the skyline for a new round and places the gorillas on it. Returns the skyline surface and the gorillas'
    positions. If BLOCK_LINE_OF_SIGHT is True, skylines with a clear straight line between the gorillas are thrown
    away until one without is made."""
    while True:
        skylineSurf, buildCoords = makeCityScape()
        gorPos = placeGorillas(buildCoords)
        if not BLOCK_LINE_OF_SIGHT or not hasLineOfSight(skylineSurf, gorPos[0], gorPos[1]):
            return skylineSurf, gorPos

def dropKeys():
    """Throws away the keys pressed so far, so they don't end up in a player's next answer. If Esc was one
    of them, asks whether to quit. Quits if the window was closed."""
    for event in waitingEvents():
        if event.type == QUIT:
            terminate()
        if event.type == KEYDOWN and event.key == K_ESCAPE:
            confirmQuit()

def waitForPlayerToPressKey():
    """Calling this function will pause the program until the user presses a key. The key is returned."""
    while True:
        key = checkForKeyPress()
        if key:
            return key
        GAME_CLOCK.tick(FPS) # without this pause between checks, waiting would keep a whole CPU core busy

def checkForKeyPress():
    """Calling this function will check if a key has recently been pressed. If so, the key is returned.
    If not, then False is returned. If the Esc key was pressed, asks whether to quit."""
    for event in waitingEvents():
        if event.type == QUIT:
            terminate()
        if event.type == KEYDOWN:
            if event.key == K_ESCAPE:
                confirmQuit()
                continue # the player said no
            return event.key
    return False

def showStartScreen(screenSurf):
    """Draws the starting introductory screen to screenSurf, with red stars rotating around the border. This screen
    remains until the user presses a key."""
    vertAdj = 0
    horAdj = 0
    SPEAKER.play(MUSIC['startTune']) # plays in the background while the stars move
    while not checkForKeyPress():
        screenSurf.fill(BLACK_COLOR)

        drawStars(screenSurf, vertAdj, horAdj)
        vertAdj += 1
        if vertAdj == 4: vertAdj = 0
        horAdj += 12
        if horAdj == 84: horAdj = 0
        """The stars on the top and bottom of the screen move one star's width each iteration through this loop and
        reset every 4 widths. The stars on the sides of the screen move 12 pixels each iteration and reset every 84 pixels."""

        drawText('P  y  t  h  o  n     G  O  R  I  L  L  A  S', screenSurf, SCR_WIDTH / 2, 50, WHITE_COLOR, BLACK_COLOR, pos='center')
        drawText('Your mission is to hit your opponent with the exploding', screenSurf, SCR_WIDTH / 2, 110, GRAY_COLOR, BLACK_COLOR, pos='center')
        drawText('banana by varying the angle and power of your throw, taking', screenSurf, SCR_WIDTH / 2, 130, GRAY_COLOR, BLACK_COLOR, pos='center')
        drawText('into account wind speed, gravity, and the city skyline.', screenSurf, SCR_WIDTH / 2, 150, GRAY_COLOR, BLACK_COLOR, pos='center')
        drawText('The wind is shown by an arrow at the bottom of the playing field,', screenSurf, SCR_WIDTH / 2, 170, GRAY_COLOR, BLACK_COLOR, pos='center')
        drawText('its length relative to its strength, and by its value.', screenSurf, SCR_WIDTH / 2, 190, GRAY_COLOR, BLACK_COLOR, pos='center')
        drawText('Press any key to continue', screenSurf, SCR_WIDTH / 2, 300, GRAY_COLOR, BLACK_COLOR, pos='center')

        updateScreen()
        GAME_CLOCK.tick(FPS)

def showGameOverScreen(screenSurf, p1name, p1score, p2name, p2score):
    """Draws the game over screen to screenSurf, showing the players' names and scores. This screen has rotating
    red stars too, and hangs around until the player presses P or S. Returns True for P (play again with the same
    settings) and False for S (go to the settings screen). Other keys are ignored, so a key pressed during the
    last throw can't skip this screen by accident."""
    p1score = str(p1score)
    p2score = str(p2score)
    vertAdj = 0
    horAdj = 0
    dropKeys() # forget keys pressed before this screen appeared, but not Esc or closing the window
    while True:
        key = checkForKeyPress()
        if key == K_p:
            return True
        if key == K_s:
            return False

        screenSurf.fill(BLACK_COLOR)

        drawStars(screenSurf, vertAdj, horAdj)
        vertAdj += 1
        if vertAdj == 4: vertAdj = 0
        horAdj += 12
        if horAdj == 84: horAdj = 0
        """The stars on the top and bottom of the screen move one star's width each iteration through this loop and
        reset every 4 widths. The stars on the sides of the screen move 12 pixels each iteration and reset every 84 pixels."""

        drawText('GAME OVER!', screenSurf, SCR_WIDTH / 2, 120, GRAY_COLOR, BLACK_COLOR, pos='center')
        drawText('Score:', screenSurf, SCR_WIDTH / 2, 155, GRAY_COLOR, BLACK_COLOR, pos='center')
        drawText(p1name, screenSurf, 225, 170, GRAY_COLOR, BLACK_COLOR)
        drawText(p1score, screenSurf, 395, 170, GRAY_COLOR, BLACK_COLOR)
        drawText(p2name, screenSurf, 225, 185, GRAY_COLOR, BLACK_COLOR)
        drawText(p2score, screenSurf, 395, 185, GRAY_COLOR, BLACK_COLOR)
        drawText('P = Play again with the same settings', screenSurf, SCR_WIDTH / 2, 250, GRAY_COLOR, BLACK_COLOR, pos='center')
        drawText('S = Change the settings', screenSurf, SCR_WIDTH / 2, 270, GRAY_COLOR, BLACK_COLOR, pos='center')
        drawText('Esc = Quit', screenSurf, SCR_WIDTH / 2, 290, GRAY_COLOR, BLACK_COLOR, pos='center')

        updateScreen()
        GAME_CLOCK.tick(FPS)

def drawStars(screenSurf, vertAdj, horAdj):
    """This function draws the red stars on the border of screenSurf."""
    for i in range(16):
        # draw top row of stars
        screenSurf.blit(STAR_SURF, (2 + (((3 - vertAdj) + i * 4) * STAR_SURF.get_width()), 3))
        # draw bottom row of stars
        screenSurf.blit(STAR_SURF, (2 + ((vertAdj + i * 4) * STAR_SURF.get_width()), SCR_HEIGHT - 7 - STAR_SURF.get_height()))

    for i in range(4):
        # draw left column of stars going down
        screenSurf.blit(STAR_SURF, (5, 6 + STAR_SURF.get_height() + (horAdj + i * 84)))
        # draw right column of stars going up
        screenSurf.blit(STAR_SURF, (SCR_WIDTH - 5 - STAR_SURF.get_width(), (SCR_HEIGHT - (6 + STAR_SURF.get_height() + (horAdj + i * 84)))))



SETTINGS_TOP = 56               # the y position of the first setting's row
SETTINGS_LINE_SPACING = 24      # pixels between rows
SETTINGS_COLUMN = SCR_WIDTH // 2 - 20 # labels end just left of this x, answers start just right of it
SETTINGS_HELP_TOP = 280         # the help area at the bottom: a line, then up to two lines of help and "Esc = Quit"
SETTINGS_TITLE = 'P  y  t  h  o  n     G  O  R  I  L  L  A  S'
HIGHLIGHT_COLOR = SUN_COLOR     # the label of the question being asked
"""The settings screen is laid out in two columns: each setting's name on the left, right-aligned, and its answer on
the right. The question being asked has a yellow label, and the help area at the bottom shows its choices and what
pressing Enter gives. Answers are shown in words (Hard, not 3) once they are given."""

def drawSettingsHelp(screenSurf, lines):
    """Replaces the help area at the bottom of the settings screen with lines (one or two strings), and how to quit."""
    pygame.draw.rect(screenSurf, BLACK_COLOR, (0, SETTINGS_HELP_TOP, SCR_WIDTH, SCR_HEIGHT - SETTINGS_HELP_TOP))
    pygame.draw.line(screenSurf, GRAY_COLOR, (60, SETTINGS_HELP_TOP + 4), (SCR_WIDTH - 60, SETTINGS_HELP_TOP + 4))
    for i, line in enumerate(lines):
        drawText(line, screenSurf, SCR_WIDTH / 2, SETTINGS_HELP_TOP + 14 + i * 20, GRAY_COLOR, BLACK_COLOR, pos='center')
    drawText('Esc = Quit', screenSurf, SCR_WIDTH / 2, SETTINGS_HELP_TOP + 54, GRAY_COLOR, BLACK_COLOR, pos='center')

def drawSettingsRow(screenSurf, row, label, answer, labelColor):
    """Draws one row of the settings screen: label right-aligned in labelColor, then answer (if any) in white. The
    row's old answer is erased first."""
    y = SETTINGS_TOP + row * SETTINGS_LINE_SPACING
    pygame.draw.rect(screenSurf, BLACK_COLOR, (0, y, SCR_WIDTH, SETTINGS_LINE_SPACING))
    text = label + ':'
    drawText(text, screenSurf, SETTINGS_COLUMN - 10 - GAME_FONT.size(text)[0], y, labelColor, BLACK_COLOR)
    if answer:
        drawText(answer, screenSurf, SETTINGS_COLUMN + 10, y, WHITE_COLOR, BLACK_COLOR)

def askSetting(screenSurf, row, label, default, maxlen, allowed=None, help=(), isValid=None):
    """Asks one setting on its row and returns the answer, or default if the player just presses Enter. help is
    shown at the bottom while the question is asked. An answer that isValid() rejects is asked again,
    with a beep."""
    y = SETTINGS_TOP + row * SETTINGS_LINE_SPACING
    drawSettingsHelp(screenSurf, help)
    while True:
        drawSettingsRow(screenSurf, row, label, '', HIGHLIGHT_COLOR)
        answer = inputMode('', screenSurf, SETTINGS_COLUMN + 10, y, WHITE_COLOR, BLACK_COLOR, maxlen=maxlen, allowed=allowed, cursorBlink=True)
        if answer == '':
            answer = default
        if isValid is None or isValid(answer):
            return answer
        SPEAKER.beep()

def askLevel(screenSurf, row, label, levels, default):
    """Asks for a level from a table like DIFFICULTIES or COMPUTER_LEVELS, typed as its number, and shows its name
    once it's chosen. The number after the last level is Random. Returns the level number, or RANDOM_LEVEL."""
    names = {level: levels[level]['name'] for level in sorted(levels)}
    randomNumber = max(levels) + 1
    names[randomNumber] = 'Random'
    choices = '   '.join(str(number) + ' = ' + name for number, name in names.items())
    allowedNumbers = ''.join(str(number) for number in names)
    number = int(askSetting(screenSurf, row, label, str(default), 1, allowedNumbers,
                            help=(choices, 'Enter = ' + names[default])))
    drawSettingsRow(screenSurf, row, label, names[number], GRAY_COLOR)
    return RANDOM_LEVEL if number == randomNumber else number

def pickLevel(level, levels):
    """Returns level, or one of levels picked at random (all equally likely) if it is RANDOM_LEVEL."""
    if level == RANDOM_LEVEL:
        return random.choice(sorted(levels))
    return level

def isNumber(text):
    """True if text is a number such as 9.8 (typing just a dot isn't)."""
    try:
        float(text)
        return True
    except ValueError:
        return False

def showSettingsScreen(screenSurf):
    """This is the screen that lets the user type in their name and settings for the game. Returns the two names,
    the points to play to, the gravity, the wind difficulty, the computer's level (None when two people play, and
    then the second name is the computer's) and the key pressed at the end: 'v' or 'p'. The wind difficulty and the
    computer's level can also be RANDOM_LEVEL."""
    screenSurf.fill(BLACK_COLOR)
    drawText(SETTINGS_TITLE, screenSurf, SCR_WIDTH / 2, 16, WHITE_COLOR, BLACK_COLOR, pos='center')
    row = 0 # each setting goes on the next row down
    computerLevel = None

    opponent = askSetting(screenSurf, row, 'Opponent', '1', 1, '12', help=('1 = Computer   2 = Human', 'Enter = Computer'))
    againstComputer = opponent == '1'
    drawSettingsRow(screenSurf, row, 'Opponent', 'Computer' if againstComputer else 'Human', GRAY_COLOR)
    row += 1

    if againstComputer:
        nameLabels = (('Your name', 'Player 1'), ("Computer's name", COMPUTER_DEFAULT_NAME))
    else:
        nameLabels = (("Player 1's name", 'Player 1'), ("Player 2's name", 'Player 2'))
    names = []
    for label, default in nameLabels:
        name = askSetting(screenSurf, row, label, default, 10, help=('Up to 10 characters', 'Enter = ' + default))
        drawSettingsRow(screenSurf, row, label, name, GRAY_COLOR)
        names.append(name)
        row += 1
    p1name, p2name = names

    if againstComputer:
        computerLevel = askLevel(screenSurf, row, 'Computer level', COMPUTER_LEVELS, DEFAULT_COMPUTER_LEVEL)
        row += 1

    difficulty = askLevel(screenSurf, row, 'Wind', DIFFICULTIES, DEFAULT_DIFFICULTY)
    row += 1

    points = int(askSetting(screenSurf, row, 'Points to win', '3', 6, '0123456789',
                            help=('How many points win the game', 'Enter = 3'), isValid=lambda text: int(text) > 0))
    drawSettingsRow(screenSurf, row, 'Points to win', str(points), GRAY_COLOR)
    row += 1

    gravityText = askSetting(screenSurf, row, 'Gravity', '9.8', 6, '0123456789.',
                             help=('Earth = 9.8   Mars = 3.7   Moon = 1.6', 'From %g to %g   Enter = 9.8' % (MIN_GRAVITY, MAX_GRAVITY)),
                             isValid=lambda text: isNumber(text) and MIN_GRAVITY <= float(text) <= MAX_GRAVITY)
    gravity = float(gravityText)
    drawSettingsRow(screenSurf, row, 'Gravity', gravityText, GRAY_COLOR)

    drawSettingsHelp(screenSurf, ('P = Play          V = View intro',))
    updateScreen()

    key = waitForPlayerToPressKey()
    while key not in (K_p, K_v):
        key = waitForPlayerToPressKey()

    return p1name, p2name, points, gravity, difficulty, computerLevel, chr(key)

def playAndWait(music):
    """Plays a PLAY string and waits until it ends, while still letting the player quit. Other keys are thrown away."""
    SPEAKER.play(music, wait=True, whileWaiting=dropKeys)

def showIntroScreen(screenSurf, p1name, p2name):
    """This is the screen that plays if the user selected "view intro" from the starting screen."""
    screenSurf.fill(SKY_COLOR)
    drawText('P  y  t  h  o  n     G  O  R  I  L  L  A  S', screenSurf, SCR_WIDTH / 2, 15, WHITE_COLOR, SKY_COLOR, pos='center')
    drawText('STARRING:', screenSurf, SCR_WIDTH / 2, 55, WHITE_COLOR, SKY_COLOR, pos='center')
    drawText('%s AND %s' % (p1name, p2name), screenSurf, SCR_WIDTH / 2, 115, WHITE_COLOR, SKY_COLOR, pos='center')

    x = 278
    y = 175

    """Like the original, each dance move lasts as long as its piece of music, followed by a short rest."""
    for i in range(2):
        drawGorilla(screenSurf, x-13, y, RIGHT_ARM_UP)
        drawGorilla(screenSurf, x+47, y, LEFT_ARM_UP)
        updateScreen()

        playAndWait(MUSIC['introDance'][i * 2])
        computerPause(0.3)

        drawGorilla(screenSurf, x-13, y, LEFT_ARM_UP)
        drawGorilla(screenSurf, x+47, y, RIGHT_ARM_UP)
        updateScreen()

        playAndWait(MUSIC['introDance'][i * 2 + 1])
        computerPause(0.3)

    for i in range(4):
        drawGorilla(screenSurf, x-13, y, LEFT_ARM_UP)
        drawGorilla(screenSurf, x+47, y, RIGHT_ARM_UP)
        updateScreen()

        playAndWait(MUSIC['introRiff'])
        computerPause(0.1)

        drawGorilla(screenSurf, x-13, y, RIGHT_ARM_UP)
        drawGorilla(screenSurf, x+47, y, LEFT_ARM_UP)
        updateScreen()

        playAndWait(MUSIC['introRiff'])
        computerPause(0.1)


def drawLevels(screenSurf, difficulty, computerLevel):
    """Draws the difficulty line at the top of the playing field: the computer's level just left of the sun (only
    against the computer) and the wind difficulty just right of it. The sun sits in the middle of the top row, so the
    line is split around it. Does nothing if difficulty is None."""
    if difficulty is None:
        return
    if computerLevel is not None:
        text = 'Computer: ' + COMPUTER_LEVELS[computerLevel]['name']
        textWidth = GAME_FONT.size(text)[0]
        drawText(text, screenSurf, SUN_X - 10 - textWidth, 2, WHITE_COLOR, SKY_COLOR)
    drawText('Wind: ' + DIFFICULTIES[difficulty]['name'], screenSurf, sunRect.right + 10, 2, WHITE_COLOR, SKY_COLOR)

def drawNames(screenSurf, p1name, p2name, winner=None):
    """Draws the players' names in the top corners of the playing field. A wide player 2 name moves left to fit.
    winner is 1 or 2 to highlight that player's name (black on yellow), or None."""
    p2x = min(538, SCR_WIDTH - 2 - GAME_FONT.size(p2name)[0])
    for playerNum, name, x in ((1, p1name, 2), (2, p2name, p2x)):
        if playerNum == winner:
            drawText(name, screenSurf, x, 2, BLACK_COLOR, HIGHLIGHT_COLOR)
        else:
            drawText(name, screenSurf, x, 2, WHITE_COLOR, SKY_COLOR)

def showRoundWinner(screenSurf, p1name, p2name, winner):
    """Highlights the name of the player who won the round (winner is 1 or 2), and says so below the sun. It isn't
    erased here, because main() draws the whole screen again for the next round."""
    drawNames(screenSurf, p1name, p2name, winner)
    text = (p1name if winner == 1 else p2name) + ' wins the round!'
    drawText(text, screenSurf, sunRect.centerx, sunRect.bottom + 10, BLACK_COLOR, HIGHLIGHT_COLOR, pos='center')
    updateScreen()

def askShotNumber(prompt, screenSurf, x, y, biggest):
    """Asks a player for an angle or a velocity until they type a number no bigger than biggest. Returns it as typed."""
    while True:
        text = inputMode(prompt, screenSurf, x, y, WHITE_COLOR, SKY_COLOR, maxlen=3, allowed='0123456789')
        if text and int(text) <= biggest:
            return text
        if text:
            # Too big: beep, erase it (as inputMode() left it) and ask again.
            SPEAKER.beep()
            drawText(prompt + text + '   ', screenSurf, x, y, SKY_COLOR, SKY_COLOR)

def getShot(screenSurf, p1name, p2name, playerNum, computerShot=None, difficulty=None, computerLevel=None):
    """getShot() is called when we want to get the angle and velocity from the player. For the computer player,
    computerShot is the (angle, velocity) it chose, and it is typed into the prompts instead of read from the keys.
    difficulty and computerLevel are only used to draw the difficulty line at the top (see drawLevels())."""
    pygame.draw.rect(screenSurf, SKY_COLOR, (0, 0, 200, 50))

    drawNames(screenSurf, p1name, p2name)
    drawLevels(screenSurf, difficulty, computerLevel) # after the clearing above, which covers part of it

    if playerNum == 1:
        x = 2
    else:
        x = 538

    dropKeys() # keys pressed before the question appeared don't count, as in the original game
    if computerShot is not None:
        angleText, velocityText = str(computerShot[0]), str(computerShot[1])
        computerTypes('Angle:  ', angleText, screenSurf, x, 18)
        computerTypes('Velocity:  ', velocityText, screenSurf, x, 34)
    else:
        angleText = askShotNumber('Angle:  ', screenSurf, x, 18, MAX_ANGLE)
        velocityText = askShotNumber('Velocity:  ', screenSurf, x, 34, MAX_VELOCITY)
    angle = int(angleText)
    velocity = int(velocityText)

    # Erase the user's input. When Enter is pressed, inputMode() leaves the prompt, the typed digits and three spaces
    # where the cursor was. Drawing exactly that text again in the sky color, at the same spots, covers all of it.
    drawText('Angle:  ' + angleText + '   ', screenSurf, x, 18, SKY_COLOR, SKY_COLOR)
    drawText('Velocity:  ' + velocityText + '   ', screenSurf, x, 34, SKY_COLOR, SKY_COLOR)
    drawShotValues(screenSurf, playerNum, angle, velocity)
    updateScreen()

    if playerNum == 2:
        angle = 180 - angle

    return (angle, velocity)

def drawShotValues(screenSurf, playerNum, angle, velocity):
    """If SHOW_SHOT_VALUES is True, shows the angle and velocity the player typed, in the same spot as the prompts.
    The numbers are written plainly, so 045 shows as 45. plotShot() calls this again after each banana frame, so the
    banana flying over the text doesn't leave holes in it."""
    if not SHOW_SHOT_VALUES:
        return
    if playerNum == 1:
        x = 2
    else:
        x = 538
    drawText('Angle:  ' + str(angle), screenSurf, x, 18, WHITE_COLOR, SKY_COLOR)
    drawText('Velocity:  ' + str(velocity), screenSurf, x, 34, WHITE_COLOR, SKY_COLOR)

def showOutOfBounds(screenSurf):
    """Shows the out of bounds message below the sun for a moment. It isn't erased here, because main() draws the
    whole screen again for the next turn."""
    drawText(OUT_OF_BOUNDS_TEXT, screenSurf, sunRect.centerx, sunRect.bottom + 10, WHITE_COLOR, SKY_COLOR, pos='center')
    updateScreen()
    computerPause(OUT_OF_BOUNDS_PAUSE) # the player can still quit meanwhile

def displayScore(screenSurf, oneScore, twoScore):
    """Draws the score on the screenSurf surface."""
    drawText(str(oneScore) + '>Score<' + str(twoScore), screenSurf, 270, 310, WHITE_COLOR, SKY_COLOR, pos='left')

def makeSkyMask(skylineSurf):
    """Returns a pygame.Mask with a bit set for every sky-colored pixel of the skyline. A banana touching any pixel
    that isn't sky has hit a building. Make a new mask after an explosion, since explosions change the skyline."""
    return pygame.mask.from_threshold(skylineSurf, SKY_COLOR, (1, 1, 1, 255)) # (1, 1, 1) means "exactly this color"

def touchesBuilding(skyMask, rect):
    """Returns True if any pixel inside rect (the part of it on the screen) isn't sky."""
    rect = rect.clip(pygame.Rect(0, 0, SCR_WIDTH, SCR_HEIGHT))
    if rect.width == 0 or rect.height == 0:
        return False
    skyPixels = skyMask.overlap_area(pygame.Mask(rect.size, fill=True), rect.topleft)
    return skyPixels < rect.width * rect.height

def bananaFlight(angle, velocity, playerNum, wind, gravity, gor1, gor2, skyMask):
    """Works out the banana's flight one frame at a time, without drawing anything. plotShot() uses it to show a
    throw, and the computer player uses it to try out throws in secret, so both always agree on where a banana goes.

    The angle is the one plotShot() gets (already mirrored for player 2). For each frame this yields a tuple of
    (x, y, bananaShape, bananaRect, inPlay, hit). inPlay is False once the banana has left the screen for good, and hit is
    None, 'gorilla1', 'gorilla2' or 'building'. The flight ends after a frame with a hit or with inPlay False.

    A banana that crosses a side edge is still in play if the wind will blow it back before it falls off the bottom.
    It can't hit anything while it's outside.

    Collisions are also checked between frames (see SUBSTEP_PIXELS). If the flight ends between two frames, the last
    tuple is for that in-between point."""
    angle = angle / 180.0 * math.pi
    initXVel = math.cos(angle) * velocity
    initYVel = math.sin(angle) * velocity
    gorWidth, gorHeight = GOR_DOWN_SURF.get_size()
    gor1rect = pygame.Rect(gor1[0], gor1[1], gorWidth, gorHeight)
    gor2rect = pygame.Rect(gor2[0], gor2[1], gorWidth, gorHeight)

    # startx and starty start as the upper left corner of the gorilla.
    if playerNum == 1:
        startx, starty = gor1
    else:
        startx, starty = gor2
        startx += gorWidth
    starty -= getBananaRect(0, 0, UP).height + BAN_UP_SURF.get_size()[1]

    def position(t):
        x = startx + (initXVel * t) + (0.5 * (wind / 5) * t**2)
        y = starty + ((-1 * (initYVel * t)) + (0.5 * gravity * t**2))
        """This is basically the equation that describes the banana's arc."""
        return x, y

    def comesBack(x, t):
        """True if the wind will blow a banana that is past a side edge at time t back over that edge before it falls
        off the bottom. simulateThrows() has its own version of this: change both together."""
        pull = wind / 5
        if (x <= 3 and pull <= 0) or (x >= SCR_WIDTH - 10 and pull >= 0):
            return False # the wind isn't pushing it back
        edge = 3 if x <= 3 else SCR_WIDTH - 10
        speed = initXVel + pull * t
        root = math.sqrt(speed * speed - 2 * pull * (x - edge))
        wait = (-speed + root) / pull if pull > 0 else (-speed - root) / pull # the time until it's back at the edge
        return position(t + wait)[1] < SCR_HEIGHT

    def check(x, y, t, shape):
        """Returns (bananaRect, inPlay, hit) for the banana at x, y at time t with this shape."""
        outside = x >= SCR_WIDTH - 10 or x <= 3
        inPlay = y < SCR_HEIGHT and (not outside or comesBack(x, t))
        bananaRect = getBananaRect(x, y, shape)
        if shape == UP or shape == DOWN:
            bananaRect.left -= 2
            bananaRect.top += 2
        hit = None
        if inPlay and not outside and y > 0:
            if bananaRect.colliderect(gor1rect):
                hit = 'gorilla1'
            elif bananaRect.colliderect(gor2rect):
                hit = 'gorilla2'
            elif touchesBuilding(skyMask, bananaRect):
                hit = 'building'
        return bananaRect, inPlay, hit

    # The frames proper start at t = 1.0, but the flight starts at the gorilla's hand (t = 0), so the stretch in
    # between is checked too, and about every 0.1 one of its points is yielded as an extra frame to draw. Between two frames, the banana is checked at in-between points (sub-steps), so it never moves
    # more than SUBSTEP_PIXELS between checks and can't jump over a building or a gorilla. Before the first frame
    # the banana counts as UP; between two frames it keeps the shape of the earlier one.
    prevT = 0.0
    prevX, prevY = position(prevT)
    prevShape = UP
    bananaShape = UP
    t = 1.0
    earlyFrames = 0 # how many extra frames before t = 1.0 have been yielded
    while True:
        x, y = position(t)
        dx, dy = x - prevX, y - prevY
        steps = max(1, int(math.ceil(math.sqrt(dx * dx + dy * dy) / SUBSTEP_PIXELS)))
        for step in range(1, steps):
            subT = prevT + step * (t - prevT) / steps
            subX, subY = position(subT)
            bananaRect, inPlay, hit = check(subX, subY, subT, prevShape)
            if hit or not inPlay:
                yield subX, subY, prevShape, bananaRect, inPlay, hit
                return
            if prevT == 0.0 and step * 10 >= (earlyFrames + 1) * steps: # up to 9 frames, about 0.1 apart
                # Checked as UP, but drawn spinning, timed so that the spin runs on into UP at t = 1.0.
                framesLeft = min(9, steps - 1) - earlyFrames
                earlyShape = (UP - framesLeft) % 4
                yield subX, subY, earlyShape, getBananaRect(subX, subY, earlyShape), inPlay, hit
                earlyFrames += 1

        bananaRect, inPlay, hit = check(x, y, t, bananaShape)
        yield x, y, bananaShape, bananaRect, inPlay, hit
        if hit or not inPlay:
            return

        prevT, prevX, prevY, prevShape = t, x, y, bananaShape
        bananaShape = nextBananaShape(bananaShape)
        t += 0.1 # go forward in the plot.

def plotShot(screenSurf, skylineSurf, angle, velocity, playerNum, wind, gravity, gor1, gor2, difficulty=None, computerLevel=None, p1name=None, p2name=None):
    # The names, difficulty and computerLevel are only used to repair the text at the top (see repairText()).
    typedAngle = angle if playerNum == 1 else 180 - angle # undo getShot()'s mirroring, to show what was typed

    def repairText():
        """Draws the text at the top again, in case the banana or an explosion covered part of it."""
        if p1name is not None and p2name is not None:
            drawNames(screenSurf, p1name, p2name)
        drawShotValues(screenSurf, playerNum, typedAngle, velocity)
        drawLevels(screenSurf, difficulty, computerLevel)

    if playerNum == 1:
        gorImg = LEFT_ARM_UP
    else:
        gorImg = RIGHT_ARM_UP
    """The player 1 gorilla on the left uses his left arm to throw, the player 2 gorilla on the right uses his
    right arm to throw."""

    if playerNum == 1:
        startx = gor1[0]
        starty = gor1[1]
    elif playerNum == 2:
        startx = gor2[0]
        starty = gor2[1]

    drawGorilla(screenSurf, startx, starty, gorImg)
    # The banana rests on the raised hand: these numbers are where the hand is in the gorilla pictures.
    handRect = getBananaRect(startx + (1 if playerNum == 1 else 18), starty - 4, UP)
    drawBanana(screenSurf, UP, handRect.left, handRect.top)
    updateScreen()
    SPEAKER.play(MUSIC['throw']) # plays in the background as the banana flies
    time.sleep(0.3)
    screenSurf.blit(skylineSurf, handRect, handRect) # erase the banana from the hand
    drawGorilla(screenSurf, startx, starty, BOTH_ARMS_DOWN)
    updateScreen()
    """Draw the gorilla throwing the banana."""

    sunHit = False
    bananaSurfs = {UP: BAN_UP_SURF, DOWN: BAN_DOWN_SURF, LEFT: BAN_LEFT_SURF, RIGHT: BAN_RIGHT_SURF}

    frameEnd = time.perf_counter() # when the step being shown should end
    for x, y, bananaShape, bananaRect, inPlay, hit in bananaFlight(angle, velocity, playerNum, wind, gravity, gor1, gor2, makeSkyMask(skylineSurf)):
        if inPlay and y > 0:
            if sunRect.collidepoint(x, y):
                # banana has hit the sun, so draw the "shocked" face.
                sunHit = True

            # draw the appropriate sun face
            drawSun(screenSurf, shocked=sunHit)

            if hit in ('gorilla1', 'gorilla2'):
                """The explosion is centered on the gorilla, not on the banana, so it covers the whole gorilla wherever it was hit.

                Note that we draw the explosion on the screen (on screenSurf) and on the separate skyline surface (on skylineSurf).
                This is done so that bananas won't hit the sun or any text and accidentally think they've hit something. We also want
                the skylineSurf surface object to keep track of what chunks of the buildings are left."""
                gorRect = GOR_DOWN_SURF.get_rect(topleft=gor1 if hit == 'gorilla1' else gor2)
                SPEAKER.play(MUSIC['gorillaHit'])
                doExplosion(screenSurf, skylineSurf, gorRect.centerx, gorRect.centery, explosionSize=int(GOR_EXPLOSION_SIZE*2/3), speed=0.005)
                doExplosion(screenSurf, skylineSurf, gorRect.centerx, gorRect.centery, explosionSize=GOR_EXPLOSION_SIZE, speed=0.005)
                drawSun(screenSurf)
                repairText()
                return hit
            elif hit == 'building':
                # banana has hit a building
                SPEAKER.play(MUSIC['buildingHit'])
                doExplosion(screenSurf, skylineSurf, bananaRect.centerx, bananaRect.centery)
                screenSurf.fill(SKY_COLOR, bananaRect) # erase banana
                drawSun(screenSurf)
                repairText()
                return 'building'

        screenSurf.blit(bananaSurfs[bananaShape], (bananaRect.topleft))
        arrowRect = drawBananaArrow(screenSurf, bananaRect) if SHOW_BANANA_ARROW and inPlay else None
        updateScreen()
        dropKeys() # the player can quit while the banana flies
        # Wait only for what is left of this step's time. If it is already over (slow drawing, or the quit question was
        # on the screen), go on at once, without rushing the next steps to catch up.
        now = time.perf_counter()
        frameEnd = max(frameEnd + BANANA_FRAME_TIME, now)
        time.sleep(frameEnd - now)

        # Erase the banana. Just after the throw it can overlap a gorilla or a building, so put back what was there.
        screenSurf.blit(skylineSurf, bananaRect, bananaRect)
        if arrowRect is not None:
            screenSurf.blit(skylineSurf, arrowRect, arrowRect)
        drawGorilla(screenSurf, gor1[0], gor1[1])
        drawGorilla(screenSurf, gor2[0], gor2[1])
        repairText()
    drawSun(screenSurf)
    # bananaRect is where the flight ended. Above the top of the screen, the player couldn't see the banana leave.
    if bananaRect.bottom <= 0:
        return 'missUnseen'
    return 'miss'


# The computer player.

def simulateThrow(typedAngle, velocity, playerNum, wind, gravity, gor1, gor2, skyMask):
    """Works out a throw without drawing it, using the same bananaFlight() as a real throw. The angle is the one a
    player would type. Returns (hit, x, y): hit is 'gorilla1', 'gorilla2', 'building' or 'miss', and x, y is the
    middle of the banana where its flight ended."""
    angle = typedAngle if playerNum == 1 else 180 - typedAngle
    for x, y, bananaShape, bananaRect, inPlay, hit in bananaFlight(angle, velocity, playerNum, wind, gravity, gor1, gor2, skyMask):
        pass
    return hit or 'miss', bananaRect.centerx, bananaRect.centery

FLIGHT_TIMES = [1.0]
"""The values of t that bananaFlight() goes through: 1.0, 1.1, 1.2 and so on. They are made the same way, by adding
0.1 again and again, so they match bananaFlight() exactly (adding 0.1 many times gives slightly different numbers than
multiplying, and a tiny difference could move a banana by one pixel). simulateThrows() adds more as it needs them."""

FLIGHT_FRAMES_PER_STEP = 64     # simulateThrows() works out this many frames of every flight at a time
SUBSTEP_PIXELS = 4              # collisions are checked at least every this many pixels of the banana's path
FLIGHT_MAX_FRAMES = 20000       # a flight that hasn't ended by now counts as a miss (only possible when gravity is very low)

def flightTimes(count):
    while len(FLIGHT_TIMES) < count:
        FLIGHT_TIMES.append(FLIGHT_TIMES[-1] + 0.1)
    return numpy.array(FLIGHT_TIMES[:count])

def buildingTable(skylineSurf):
    """Returns a table for counting building pixels quickly: entry [y, x] holds how many pixels that aren't sky are
    above and to the left of pixel (x, y) (a "summed-area table"). The building pixels in any rectangle can then be
    counted from just four entries, without looking at every pixel."""
    pixels = pygame.surfarray.array3d(skylineSurf) # [x, y, color]
    building = (pixels[:, :, 0] != SKY_COLOR[0]) | (pixels[:, :, 1] != SKY_COLOR[1]) | (pixels[:, :, 2] != SKY_COLOR[2])
    table = numpy.zeros((SCR_HEIGHT + 1, SCR_WIDTH + 1), dtype=numpy.int32)
    table[1:, 1:] = building.T.cumsum(axis=0, dtype=numpy.int32).cumsum(axis=1, dtype=numpy.int32)
    return table

def simulateThrows(throws, playerNum, wind, gravity, gor1, gor2, table):
    """Works out many throws at once, with exactly the same results as simulateThrow() gives for each one, but much
    faster: numpy calculates a whole block of frames of every flight in one go, instead of one frame of one flight at
    a time. throws is a list of (angle, velocity) as a player would type them, and table comes from buildingTable().
    Returns a list with a (hit, x, y) for each throw, like simulateThrow().

    It follows bananaFlight() step by step: the same arc, the banana's rectangle cut down to whole pixels the same way
    pygame.Rect does (towards zero), the same order of checks (gorilla 1, gorilla 2, then buildings, and only while
    the banana is on the screen and below the top edge), and the flight ends at the first frame with a hit or with the
    banana off the screen."""
    count = len(throws)
    if count == 0:
        return []
    gorWidth, gorHeight = GOR_DOWN_SURF.get_size()

    # Where each flight starts and its starting speeds, worked out exactly as bananaFlight() does.
    if playerNum == 1:
        startx, starty = gor1
    else:
        startx, starty = gor2
        startx += gorWidth
    starty -= getBananaRect(0, 0, UP).height + BAN_UP_SURF.get_size()[1]
    xVel = numpy.empty(count)
    yVel = numpy.empty(count)
    for i, (typedAngle, velocity) in enumerate(throws):
        angle = typedAngle if playerNum == 1 else 180 - typedAngle
        angle = angle / 180.0 * math.pi
        xVel[i] = math.cos(angle) * velocity
        yVel[i] = math.sin(angle) * velocity
    windPull = 0.5 * (wind / 5)
    gravityPull = 0.5 * gravity

    # The banana's size and position shift for each of its four shapes, as bananaFlight() works them out.
    shapeWidth = numpy.array([getBananaRect(0, 0, shape).width for shape in range(4)], dtype=numpy.int32)
    shapeHeight = numpy.array([getBananaRect(0, 0, shape).height for shape in range(4)], dtype=numpy.int32)
    shapeShiftX = numpy.array([-2 if shape in (UP, DOWN) else 0 for shape in range(4)], dtype=numpy.int32)
    shapeShiftY = numpy.array([2 if shape in (UP, DOWN) else 0 for shape in range(4)], dtype=numpy.int32)

    def position(rows, t):
        """The banana's x and y at times t (an array with one row per throw in rows), as bananaFlight() works them out."""
        tSquared = t ** 2
        shape = (-1,) + (1,) * (t.ndim - 1)
        x = startx + (xVel[rows].reshape(shape) * t) + (windPull * tSquared)
        y = starty + ((-1 * (yVel[rows].reshape(shape) * t)) + (gravityPull * tSquared))
        return x, y

    def comesBack(rows, x, y, t):
        """True where the banana is past a side edge but the wind will blow it back, as bananaFlight()'s comesBack()
        works it out. rows and t only have to broadcast to the shape of x and y."""
        back = numpy.zeros(x.shape, bool)
        pull = wind / 5
        if pull == 0:
            return back
        edge = 3 if pull > 0 else SCR_WIDTH - 10 # the only edge this wind can blow a banana back over
        waiting = ((x <= edge) if pull > 0 else (x >= edge)) & (y < SCR_HEIGHT)
        if not waiting.any():
            return back
        throw = numpy.broadcast_to(rows, x.shape)[waiting]
        t = numpy.broadcast_to(t, x.shape)[waiting]
        speed = xVel[throw] + pull * t
        root = numpy.sqrt(speed * speed - 2 * pull * (x[waiting] - edge))
        backT = t + ((-speed + root) / pull if pull > 0 else (-speed - root) / pull)
        back[waiting] = starty + ((-1 * (yVel[throw] * backT)) + (gravityPull * backT ** 2)) < SCR_HEIGHT
        return back

    def check(rows, x, y, t, shape):
        """Checks the banana of the throws in rows at x, y (arrays) at times t with these shapes, as bananaFlight()'s check() does. Returns arrays of
        (ends, hit code: 0 none, 1 gorilla 1, 2 gorilla 2, 3 building, middle x, middle y)."""
        left = x.astype(numpy.int32) + shapeShiftX[shape] # astype() cuts towards zero, as pygame.Rect does
        top = y.astype(numpy.int32) + shapeShiftY[shape]
        right = left + shapeWidth[shape]
        bottom = top + shapeHeight[shape]
        outside = (x >= SCR_WIDTH - 10) | (x <= 3)
        inPlay = (y < SCR_HEIGHT) & (~outside | comesBack(rows, x, y, t))
        checked = inPlay & ~outside & (y > 0)
        hitsGor1 = checked & (left < gor1[0] + gorWidth) & (gor1[0] < right) & (top < gor1[1] + gorHeight) & (gor1[1] < bottom)
        hitsGor2 = checked & ~hitsGor1 & (left < gor2[0] + gorWidth) & (gor2[0] < right) & (top < gor2[1] + gorHeight) & (gor2[1] < bottom)
        # Building pixels inside the banana's rectangle, cut to the screen, counted from the summed-area table.
        cl = numpy.minimum(numpy.maximum(left, 0), SCR_WIDTH)
        cr = numpy.minimum(numpy.maximum(right, 0), SCR_WIDTH)
        ct = numpy.minimum(numpy.maximum(top, 0), SCR_HEIGHT)
        cb = numpy.minimum(numpy.maximum(bottom, 0), SCR_HEIGHT)
        buildingPixels = table[cb, cr] - table[ct, cr] - table[cb, cl] + table[ct, cl]
        hitsBuilding = checked & ~hitsGor1 & ~hitsGor2 & (cr > cl) & (cb > ct) & (buildingPixels > 0)
        code = numpy.where(hitsGor1, 1, numpy.where(hitsGor2, 2, numpy.where(hitsBuilding, 3, 0)))
        # The middle of the banana's rectangle, as pygame.Rect's centerx and centery work it out.
        return ~inPlay | (code > 0), code, left + shapeWidth[shape] // 2, top + shapeHeight[shape] // 2

    def steps(dx, dy):
        """How many steps bananaFlight() splits a stretch of the flight into."""
        return numpy.maximum(1, numpy.ceil(numpy.sqrt(dx * dx + dy * dy) / SUBSTEP_PIXELS).astype(numpy.int64))

    def needsSubsteps(prevX, prevY, x, y, dt):
        """True for the stretches between two points where an in-between point could end the flight. A stretch
        whose banana stays in open sky, away from the gorillas and the screen's edges, can't: its in-between points
        would all find nothing, so skipping them gives the same result. The arc can bulge past its two ends by at
        most acceleration x dt^2 / 8, so the box around them is made that much bigger, plus the banana's size."""
        bulgeX = abs(wind / 5.0) * dt * dt / 8.0 + 1
        bulgeY = abs(gravity) * dt * dt / 8.0 + 1
        lowX, highX = numpy.minimum(prevX, x) - bulgeX, numpy.maximum(prevX, x) + bulgeX
        lowY, highY = numpy.minimum(prevY, y) - bulgeY, numpy.maximum(prevY, y) + bulgeY
        nearEdge = (lowX <= 3) | (highX >= SCR_WIDTH - 10) | (highY >= SCR_HEIGHT)
        # The banana's rectangle reaches at most 4 pixels left of and 13 pixels right of and below its point.
        left, right = numpy.floor(lowX).astype(numpy.int64) - 4, numpy.ceil(highX).astype(numpy.int64) + 13
        top, bottom = numpy.floor(lowY).astype(numpy.int64) - 4, numpy.ceil(highY).astype(numpy.int64) + 13
        nearGorilla = numpy.zeros(left.shape, bool)
        for gor in (gor1, gor2):
            nearGorilla |= (left < gor[0] + gorWidth) & (gor[0] < right) & (top < gor[1] + gorHeight) & (gor[1] < bottom)
        cl, cr = numpy.clip(left, 0, SCR_WIDTH), numpy.clip(right, 0, SCR_WIDTH)
        ct, cb = numpy.clip(top, 0, SCR_HEIGHT), numpy.clip(bottom, 0, SCR_HEIGHT)
        nearBuilding = (table[cb, cr] - table[ct, cr] - table[cb, cl] + table[ct, cl]) > 0
        return nearEdge | nearGorilla | nearBuilding

    def checkStretches(rows, prevT, t, n, shape):
        """Checks the in-between points of some stretches of flights, one stretch per entry of the arrays: rows (the
        throws), prevT and t (the stretch's start and end times), n (its number of steps) and shape (the banana's
        shape). Returns arrays (ends, code, middleX, middleY) with the first in-between point where each stretch's
        flight ends (ends False if none does)."""
        stretches = len(rows)
        ends = numpy.zeros(stretches, bool)
        code = numpy.zeros(stretches, numpy.int64)
        middleX = numpy.zeros(stretches, numpy.int64)
        middleY = numpy.zeros(stretches, numpy.int64)
        counts = n - 1
        total = int(counts.sum())
        if total == 0:
            return ends, code, middleX, middleY
        stretch = numpy.repeat(numpy.arange(stretches), counts) # which stretch each in-between point belongs to
        j = numpy.arange(total) - numpy.repeat(numpy.cumsum(counts) - counts, counts) + 1 # its step number, from 1
        pt = prevT[stretch]
        subT = pt + (j * (t[stretch] - pt)) / n[stretch] # in the same order as bananaFlight(), for the same numbers
        tSquared = subT ** 2
        throw = rows[stretch]
        subX = startx + (xVel[throw] * subT) + (windPull * tSquared)
        subY = starty + ((-1 * (yVel[throw] * subT)) + (gravityPull * tSquared))
        pointEnds, pointCode, pointMX, pointMY = check(throw, subX, subY, subT, shape[stretch])
        endPoints = numpy.nonzero(pointEnds)[0]
        endStretches, first = numpy.unique(stretch[endPoints], return_index=True) # the first ending point of each
        firstPoints = endPoints[first]
        ends[endStretches] = True
        code[endStretches] = pointCode[firstPoints]
        middleX[endStretches] = pointMX[firstPoints]
        middleY[endStretches] = pointMY[firstPoints]
        return ends, code, middleX, middleY

    results = [None] * count

    def finish(rows, ends, code, middleX, middleY):
        """ends and the rest have one row per throw in rows, and their points in the order of the flight. Records
        the throws that end at one of those points, and returns which rows are still flying."""
        ended = ends.any(axis=1)
        endRows = numpy.nonzero(ended)[0]
        k = ends[endRows].argmax(axis=1) # the first point where each of these flights ends
        for throwIndex, c, mx, my in zip(rows[endRows].tolist(), code[endRows, k].tolist(),
                                         middleX[endRows, k].tolist(), middleY[endRows, k].tolist()):
            results[throwIndex] = (('miss', 'gorilla1', 'gorilla2', 'building')[c], mx, my)
        return ~ended

    # The stretch from the gorilla's hand (t = 0) to the first frame (t = 1.0). The banana counts as UP there.
    active = numpy.arange(count) # the throws whose banana is still flying
    firstT = FLIGHT_TIMES[0]
    startX, startY = startx + (xVel * 0.0) + (windPull * 0.0 ** 2), starty + ((-1 * (yVel * 0.0)) + (gravityPull * 0.0 ** 2))
    frameX, frameY = position(active, numpy.full((count, 1), firstT))
    n = steps(frameX[:, 0] - startX, frameY[:, 0] - startY)
    n[~needsSubsteps(startX, startY, frameX[:, 0], frameY[:, 0], firstT)] = 1
    ends, code, middleX, middleY = checkStretches(active, numpy.zeros(count), numpy.full(count, firstT), n, numpy.full(count, UP))
    active = active[finish(active, ends[:, None], code[:, None], middleX[:, None], middleY[:, None])]

    lastX = lastY = None # each flying throw's position at the last frame worked out
    firstFrame = 0
    while len(active) and firstFrame < FLIGHT_MAX_FRAMES:
        t = flightTimes(firstFrame + FLIGHT_FRAMES_PER_STEP)[firstFrame:]
        frames = len(t)
        x, y = position(active, numpy.repeat(t[None, :], len(active), axis=0))
        frameShape = (UP + firstFrame + numpy.arange(frames)) % 4
        frameEnds, frameCode, frameMX, frameMY = check(active[:, None], x, y, t[None, :], frameShape[None, :]) # one shape per frame, for every throw

        # The stretch before each frame starts at the frame before. (The first frame's stretch is already done.)
        if firstFrame == 0:
            prevX, prevY = numpy.column_stack([x[:, :1], x[:, :-1]]), numpy.column_stack([y[:, :1], y[:, :-1]])
            prevT = numpy.concatenate([t[:1], t[:-1]])
        else:
            prevX, prevY = numpy.column_stack([lastX, x[:, :-1]]), numpy.column_stack([lastY, y[:, :-1]])
            prevT = numpy.concatenate([[FLIGHT_TIMES[firstFrame - 1]], t[:-1]])
        n = steps(x - prevX, y - prevY)
        # Only stretches that need in-between points get them. The stretches after a frame that ends the flight
        # don't need any either.
        over = numpy.zeros(x.shape, bool)
        over[:, 1:] = numpy.logical_or.accumulate(frameEnds, axis=1)[:, :-1]
        n[~needsSubsteps(prevX, prevY, x, y, (t - prevT)[None, :]) | over] = 1
        stretchRows, stretchFrames = numpy.nonzero(n > 1)
        subEnds = numpy.zeros(x.shape, bool)
        subCode, subMX, subMY = (numpy.zeros(x.shape, numpy.int64) for i in range(3))
        if len(stretchRows):
            ends, code, middleX, middleY = checkStretches(active[stretchRows], prevT[stretchFrames], t[stretchFrames],
                                                          n[stretchRows, stretchFrames], (frameShape[stretchFrames] + 3) % 4)
            subEnds[stretchRows, stretchFrames] = ends
            subCode[stretchRows, stretchFrames] = code
            subMX[stretchRows, stretchFrames] = middleX
            subMY[stretchRows, stretchFrames] = middleY

        # Each frame's in-between points come before the frame itself.
        stillFlying = finish(active, numpy.stack([subEnds, frameEnds], axis=2).reshape(len(active), -1),
                             numpy.stack([subCode, frameCode], axis=2).reshape(len(active), -1),
                             numpy.stack([subMX, frameMX], axis=2).reshape(len(active), -1),
                             numpy.stack([subMY, frameMY], axis=2).reshape(len(active), -1))
        lastX, lastY = x[stillFlying, -1], y[stillFlying, -1]
        active = active[stillFlying]
        firstFrame += frames

    for i in active: # flights that never ended
        results[i] = ('miss', 0, 0)
    return results

def isSafeAim(angle, velocity, gravity):
    """True if a throw is within COMPUTER_SAFE_AIM. The velocity needed to cross the city grows with the square root of
    the gravity, so the velocity limit does too."""
    s = COMPUTER_SAFE_AIM
    return s['minAngle'] <= angle <= s['maxAngle'] and velocity <= s['maxVelocity'] * math.sqrt(gravity / 9.8)

def chooseComputerShot(playerNum, wind, gravity, gor1, gor2, skylineSurf):
    """Returns the (angle, velocity) the computer would like to throw, before any error is added. It tries the
    throws in COMPUTER_SEARCH and, if some would hit the other gorilla, picks one surrounded by other hits, so that
    a small error still has a fair chance of hitting. Throws outside COMPUTER_SAFE_AIM are only picked if none of the
    others would hit. If none would hit at all (a tall building may be in the way), it
    picks the throw that ends nearest the other gorilla, which usually blasts a hole in the building that's in the
    way. This doesn't use any randomness, so the same situation always gives the same answer. It never picks a
    velocity above MAX_VELOCITY."""
    if not MIN_GRAVITY <= gravity <= MAX_GRAVITY:
        raise ValueError('gravity must be from %g to %g, not %g' % (MIN_GRAVITY, MAX_GRAVITY, gravity))
    table = buildingTable(skylineSurf)
    if playerNum == 1:
        target, me, targetPos = 'gorilla2', 'gorilla1', gor2
    else:
        target, me, targetPos = 'gorilla1', 'gorilla2', gor1
    gorWidth, gorHeight = GOR_DOWN_SURF.get_size()
    targetX, targetY = targetPos[0] + gorWidth / 2.0, targetPos[1] + gorHeight / 2.0

    results = {} # (angle, velocity) -> (hit, x, y), for every throw tried so far
    def tryThrows(throws):
        # Works out all the throws in the list that haven't been tried yet, in one go (much faster than one by one).
        new = [throw for throw in dict.fromkeys(throws) if throw not in results]
        for throw, result in zip(new, simulateThrows(new, playerNum, wind, gravity, gor1, gor2, table)):
            results[throw] = result

    def tryThrow(angle, velocity):
        if (angle, velocity) not in results:
            tryThrows([(angle, velocity)])
        return results[(angle, velocity)]

    def hits(angle, velocity):
        return 0 <= angle <= 180 and 1 <= velocity <= MAX_VELOCITY and tryThrow(angle, velocity)[0] == target

    def distanceToTarget(throw):
        hit, x, y = tryThrow(*throw)
        if hit == me:
            return float('inf') # never choose to hit itself
        return math.hypot(x - targetX, y - targetY)

    s = COMPUTER_SEARCH
    aStep, vStep = s['angleStep'], s['velocityStep']
    coarse = [(a, v) for a in range(s['minAngle'], s['maxAngle'] + 1, aStep)
                     for v in range(min(s['minVelocity'], MAX_VELOCITY), min(s['maxVelocity'], MAX_VELOCITY) + 1, vStep)]

    def around(throw):
        # Every whole-number throw between this coarse throw and its coarse neighbors.
        a, v = throw
        return [(a2, v2) for a2 in range(max(a - aStep, 0), min(a + aStep, 180) + 1)
                         for v2 in range(max(v - vStep, 1), min(v + vStep, MAX_VELOCITY) + 1)]

    tryThrows(coarse)
    coarseHits = set(throw for throw in coarse if hits(*throw))
    if not coarseHits:
        best = min(coarse, key=distanceToTarget)
        tryThrows(around(best))
        return min(around(best), key=distanceToTarget)

    def coarseScore(throw):
        # How many of its coarse neighbors also hit; ties go to angles near 45 degrees, then to softer throws.
        a, v = throw
        neighbors = sum(1 for da in (-aStep, 0, aStep) for dv in (-vStep, 0, vStep) if (a + da, v + dv) in coarseHits)
        return (neighbors, -abs(a - 45), -v)
    safeHits = [throw for throw in coarseHits if isSafeAim(throw[0], throw[1], gravity)]
    center = max(safeHits or coarseHits, key=coarseScore)

    def fineScore(throw):
        # How many whole-number throws next to it (1 degree, 2 velocity) also hit; ties go to the coarse center.
        a, v = throw
        neighbors = sum(1 for da in (-1, 0, 1) for dv in (-2, -1, 0, 1, 2) if hits(a + da, v + dv))
        return (neighbors, -abs(a - center[0]) - abs(v - center[1]))
    # Try every throw the scoring below will look at in one go: the throws around the center and their neighbors.
    tryThrows([(a + da, v + dv) for a, v in around(center) for da in (-1, 0, 1) for dv in (-2, -1, 0, 1, 2)
               if 0 <= a + da <= 180 and 1 <= v + dv <= MAX_VELOCITY])
    return max([throw for throw in around(center) if hits(*throw) and (not safeHits or isSafeAim(throw[0], throw[1], gravity))],
               key=fineScore)

def newComputerRound(level):
    """Returns what the computer remembers during a round, at the start of one: its current aim error (full size)
    and the wind of its last throw (none yet). Pass it to computerShot() and computerMissed()."""
    return {'aimError': COMPUTER_LEVELS[level]['aimError'], 'lastWind': None}

def computerShot(memory, level, playerNum, wind, gravity, gor1, gor2, skylineSurf):
    """Returns the (angle, velocity) the computer throws, as a player would type it. On the first throw of a round,
    the wind makes its aim error bigger (see firstThrowAimError). On later throws, if the wind changed since its
    last throw, its aim error first grows by the level's windSetback for each unit of change (but never beyond the
    level's starting aimError). Then it finds its best throw for the current wind and adds its aim error."""
    settings = COMPUTER_LEVELS[level]
    if memory['lastWind'] is None:
        aimError = firstThrowAimError(level, wind)
    else:
        windChange = abs(wind - memory['lastWind'])
        memory['aimError'] = min(memory['aimError'] * (1 + settings['windSetback'] * windChange), settings['aimError'])
        aimError = memory['aimError']
    memory['lastWind'] = wind
    bestShot = chooseComputerShot(playerNum, wind, gravity, gor1, gor2, skylineSurf)
    return addAimError(bestShot[0], bestShot[1], aimError)

def firstThrowAimError(level, wind):
    """The aim error of the computer's first throw in a round: the level's aimError, made bigger by the wind's
    strength, as the computer has to guess how far the wind will push the banana."""
    settings = COMPUTER_LEVELS[level]
    return settings['aimError'] * (1 + settings['windAimPenalty'] * abs(wind) / float(COMPUTER_FULL_PENALTY_WIND))

def computerMissed(memory, level):
    """After a miss, the aim error shrinks by a random amount around the level's errorShrink, staying between
    COMPUTER_MIN_AIM_ERROR and the level's starting aimError."""
    settings = COMPUTER_LEVELS[level]
    shrink = random.uniform(settings['errorShrink'] - COMPUTER_SHRINK_VARIATION, settings['errorShrink'] + COMPUTER_SHRINK_VARIATION)
    memory['aimError'] = min(max(memory['aimError'] * shrink, COMPUTER_MIN_AIM_ERROR), settings['aimError'])

def addAimError(angle, velocity, aimError, angleChance=None, velocityChance=None):
    """Spoils a throw on purpose. The angle moves by aimError degrees times a random bell-curve number, and the
    velocity by aimError percent times another one. Neither random number counts for more than COMPUTER_MAX_ERROR, up or
    down, so no throw is absurdly far off. Both results are rounded to whole numbers, as a player has to type.
    angleChance and velocityChance replace the random numbers; the calibration script uses them to repeat tests."""
    if angleChance is None:
        angleChance = random.gauss(0, 1)
    if velocityChance is None:
        velocityChance = random.gauss(0, 1)
    angleChance = min(max(angleChance, -COMPUTER_MAX_ERROR), COMPUTER_MAX_ERROR)
    velocityChance = min(max(velocityChance, -COMPUTER_MAX_ERROR), COMPUTER_MAX_ERROR)
    angle = int(round(angle + aimError * angleChance))
    velocity = int(round(velocity * (1 + aimError * velocityChance / 100.0)))
    return min(max(angle, 0), 180), min(max(velocity, 1), MAX_VELOCITY)

def computerPause(seconds):
    """Waits, while still letting the player quit with Esc or by closing the window. Keys pressed meanwhile are
    thrown away, so they don't end up in the player's next answer."""
    endTime = time.time() + seconds
    while time.time() < endTime:
        dropKeys()
        pygame.time.wait(10)

def computerTypes(prompt, text, screenSurf, x, y):
    """Shows the computer typing text after prompt, one key at a time, the way inputMode() shows a player typing."""
    for typed in range(len(text) + 1):
        drawText(prompt + text[:typed] + '_', screenSurf, x, y, WHITE_COLOR, SKY_COLOR)
        updateScreen()
        computerPause(COMPUTER_TYPING_DELAY)
    drawText(prompt + text + '   ', screenSurf, x, y, WHITE_COLOR, SKY_COLOR) # as inputMode() leaves it after Enter
    updateScreen()

def victoryDance(screenSurf, x, y):
    """Given the x,y coordinates of the topleft corner of the gorilla sprite, this goes through
    the victory dance routine of the gorilla where they start waving their arms in the air."""
    for i in range(4):
        screenSurf.blit(GOR_LEFT_SURF, (x, y))
        updateScreen()
        playAndWait(MUSIC['victory'])
        computerPause(0.2)
        screenSurf.blit(GOR_RIGHT_SURF, (x, y))
        updateScreen()
        playAndWait(MUSIC['victory'])
        computerPause(0.2)


def getBananaRect(x, y, shape):
    if shape == UP:
        return pygame.Rect((x, y), BAN_UP_SURF.get_size())
    if shape == DOWN:
        return pygame.Rect((x, y), BAN_DOWN_SURF.get_size())
    if shape == LEFT:
        return pygame.Rect((x, y), BAN_LEFT_SURF.get_size())
    if shape == RIGHT:
        return pygame.Rect((x, y), BAN_RIGHT_SURF.get_size())

def clampWind(wind, difficulty):
    """Keeps the wind between -windLimit and +windLimit for the given difficulty."""
    limit = DIFFICULTIES[difficulty]['windLimit']
    return max(-limit, min(limit, wind))

def getWind(difficulty):
    """Randomly determine what the wind speed and direction should be at the start of a round."""
    low, high = DIFFICULTIES[difficulty]['startWind']
    wind = random.randint(low, high)
    if random.randint(0, 1):
        wind *= -1
    return clampWind(wind, difficulty)

def changeWind(wind, difficulty):
    """Returns the wind for the next throw of the same round. A random amount from -windChange to +windChange is
    added, so the wind may stay the same, get stronger or weaker, or change direction."""
    change = DIFFICULTIES[difficulty]['windChange']
    return clampWind(wind + random.randint(-change, change), difficulty)

def drawWind(screenSurf, wind, difficulty):
    """Draws the wind arrow on the screenSurf object at the bottom of the screen, and the wind strength next to it
    if the difficulty shows it. The "wind" parameter comes from a call to getWind() or changeWind()."""
    if DIFFICULTIES[difficulty]['showWindValue']:
        text = 'Wind: ' + str(abs(wind))
        # Put the text left of the farthest point the arrow can reach, so the two never overlap.
        maxArrowLength = max(d['windLimit'] for d in DIFFICULTIES.values()) * 3
        textWidth, textHeight = GAME_FONT.size(text)
        drawText(text, screenSurf, int(SCR_WIDTH / 2) - maxArrowLength - 10 - textWidth, SCR_HEIGHT - textHeight, WHITE_COLOR, SKY_COLOR)

    if wind != 0:
        wind *= 3
        pygame.draw.line(screenSurf, EXPLOSION_COLOR, (int(SCR_WIDTH / 2), SCR_HEIGHT - 5), (int(SCR_WIDTH / 2) + wind, SCR_HEIGHT - 5))
        # draw the arrow end
        if wind > 0: arrowDir = -2
        else:        arrowDir = 2
        pygame.draw.line(screenSurf, EXPLOSION_COLOR, (int(SCR_WIDTH / 2) + wind, SCR_HEIGHT - 5), (int(SCR_WIDTH / 2) + wind + arrowDir, SCR_HEIGHT - 5 - 2))
        pygame.draw.line(screenSurf, EXPLOSION_COLOR, (int(SCR_WIDTH / 2) + wind, SCR_HEIGHT - 5), (int(SCR_WIDTH / 2) + wind + arrowDir, SCR_HEIGHT - 5 + 2))

def doExplosion(screenSurf, skylineSurf, x, y, explosionSize=BUILD_EXPLOSION_SIZE, speed=0.05):
    for r in range(1, explosionSize):
        pygame.draw.circle(screenSurf, EXPLOSION_COLOR, (x, y), r)
        pygame.draw.circle(skylineSurf, EXPLOSION_COLOR, (x, y), r)
        updateScreen()
        time.sleep(speed)
    for r in range(explosionSize, 1, -1):
        pygame.draw.circle(screenSurf, SKY_COLOR, (x, y), explosionSize)
        pygame.draw.circle(skylineSurf, SKY_COLOR, (x, y), explosionSize)
        pygame.draw.circle(screenSurf, EXPLOSION_COLOR, (x, y), r)
        pygame.draw.circle(skylineSurf, EXPLOSION_COLOR, (x, y), r)
        updateScreen()
        time.sleep(speed)
    pygame.draw.circle(screenSurf, SKY_COLOR, (x, y), 2)
    pygame.draw.circle(skylineSurf, SKY_COLOR, (x, y), 2)
    updateScreen()


def parse_args(argv=None):
    """Parse command-line arguments for Gorillas.py."""
    parser = argparse.ArgumentParser(
        prog='gorillapy',
        description='Gorillas.py - A Python/Pygame clone of the classic QBasic Gorillas game.',
    )
    parser.add_argument(
        '-f',
        '--fullscreen',
        action='store_true',
        help='Run the game in fullscreen mode.',
    )
    parser.add_argument(
        '-m',
        '--mute',
        action='store_true',
        help='Play without sound.',
    )
    return parser.parse_args(argv)


def setupDisplay(fullscreen):
    """Opens the game window, or the fullscreen display, and returns the 640x350 surface to draw the game on.

    In fullscreen the game is enlarged by the biggest whole number that fits the monitor (2x on a 1366x768 screen)
    and centered, with black borders around it. A whole number makes every game pixel an even block of screen
    pixels, so text and graphics stay sharp. Stretching by an uneven amount such as 2.13x would make some game
    pixels 2 screen pixels wide and others 3, which makes text look smudged."""
    global DISPLAY_SURF, GAME_CANVAS, SCALED_RECT

    if not fullscreen:
        DISPLAY_SURF = pygame.display.set_mode((SCR_WIDTH, SCR_HEIGHT), 0, 32)
        GAME_CANVAS = DISPLAY_SURF
        SCALED_RECT = None
        return GAME_CANVAS

    DISPLAY_SURF = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) # (0, 0) means the monitor's own resolution
    screenWidth, screenHeight = DISPLAY_SURF.get_size()
    scale = max(1, min(screenWidth // SCR_WIDTH, screenHeight // SCR_HEIGHT))
    SCALED_RECT = pygame.Rect(0, 0, SCR_WIDTH * scale, SCR_HEIGHT * scale)
    SCALED_RECT.center = (screenWidth // 2, screenHeight // 2)
    DISPLAY_SURF.fill(BLACK_COLOR) # the borders around the game
    GAME_CANVAS = pygame.Surface((SCR_WIDTH, SCR_HEIGHT)) # same pixel format as the skyline surface, for collisions
    return GAME_CANVAS

def updateScreen():
    """Shows everything drawn on the game canvas so far. Call this instead of pygame.display.update()."""
    if SCALED_RECT is not None:
        # pygame.transform.scale() copies pixels without smoothing, so each game pixel becomes a sharp block.
        if DISPLAY_SURF.get_rect().contains(SCALED_RECT):
            # Enlarge straight onto the screen, which is faster than making an enlarged copy and then drawing that.
            pygame.transform.scale(GAME_CANVAS, SCALED_RECT.size, DISPLAY_SURF.subsurface(SCALED_RECT))
        else: # the screen is smaller than the game, so only the part that fits is shown
            DISPLAY_SURF.blit(pygame.transform.scale(GAME_CANVAS, SCALED_RECT.size), SCALED_RECT)
    pygame.display.update()


def main(fullscreen=False, mute=False):
    global SPEAKER
    SPEAKER = Speaker(enabled=not mute, volume=SOUND_VOLUME)

    winSurface = setupDisplay(fullscreen)
    """winSurface is the 640x350 game canvas returned by setupDisplay(). Everything is drawn on it, and it shows up
    on the screen every time updateScreen() is called."""

    pygame.display.set_caption('Gorillas.py')

    showStartScreen(winSurface)

    settings = None # the answers from the settings screen, kept so "play again" can reuse them
    while True:
        # start a new game
        if settings is None:
            settings = showSettingsScreen(winSurface)
            showIntro = settings[-1] == 'v'
        else:
            showIntro = False # playing again with the same settings goes straight to the game
        p1name, p2name, winPoints, gravity, difficulty, computerLevel, nextScreen = settings

        # Random levels are picked here, for the whole game. settings keeps RANDOM_LEVEL, so playing again picks anew.
        difficulty = pickLevel(difficulty, DIFFICULTIES)
        computerLevel = pickLevel(computerLevel, COMPUTER_LEVELS)

        # Against the computer, a coin toss decides which side it plays on, for the whole game. Each game gets its
        # own toss, also when playing again. computerSide is 1 (left) or 2 (right), or None when two people play.
        computerSide = None
        if computerLevel is not None:
            computerSide = random.choice([1, 2])
            if computerSide == 1:
                p1name, p2name = p2name, p1name # the computer's name goes on the left

        if showIntro:
            showIntroScreen(winSurface, p1name, p2name)

        # Reset the score and make it the first player's turn.
        p1score = 0
        p2score = 0
        turn = 1

        newRound = True
        while p1score < winPoints and p2score < winPoints:
            if newRound:
                # At the start of a new round, make a new city scape, place the gorillas, and get the wind speed.
                skylineSurf, gorPos = makeRound() # Note that the city skyline goes on skylineSurf, not winSurface.
                wind = getWind(difficulty)
                if computerSide is not None:
                    computerMemory = newComputerRound(computerLevel) # full-size aim error, no wind remembered
                newRound = False

            # Do all the drawing.
            winSurface.blit(skylineSurf, (0,0))
            drawGorilla(winSurface, gorPos[0][0], gorPos[0][1], 0)
            drawGorilla(winSurface, gorPos[1][0], gorPos[1][1], 0)
            drawWind(winSurface, wind, difficulty)
            drawSun(winSurface)
            displayScore(winSurface, p1score, p2score)
            drawNames(winSurface, p1name, p2name)
            drawLevels(winSurface, difficulty, computerLevel)

            updateScreen()

            if turn == computerSide:
                shot = computerShot(computerMemory, computerLevel, turn, wind, gravity, gorPos[0], gorPos[1], skylineSurf)
                angle, velocity = getShot(winSurface, p1name, p2name, turn, shot, difficulty, computerLevel)
            else:
                angle, velocity = getShot(winSurface, p1name, p2name, turn, None, difficulty, computerLevel)
            result = plotShot(winSurface, skylineSurf, angle, velocity, turn, wind, gravity, gorPos[0], gorPos[1], difficulty, computerLevel, p1name, p2name)
            if turn == computerSide and result != ('gorilla2' if turn == 1 else 'gorilla1'):
                computerMissed(computerMemory, computerLevel) # it aims a little better next time this round

            if result == 'missUnseen': # the banana went out where the player couldn't see it
                showOutOfBounds(winSurface)
            elif result == 'gorilla1':
                showRoundWinner(winSurface, p1name, p2name, 2)
                victoryDance(winSurface, gorPos[1][0], gorPos[1][1])
                p2score += 1
                newRound = True
            elif result == 'gorilla2':
                showRoundWinner(winSurface, p1name, p2name, 1)
                victoryDance(winSurface, gorPos[0][0], gorPos[0][1])
                p1score += 1
                newRound = True

            if not newRound:
                # The round goes on, so the wind may change before the next throw (a new round gets a new wind).
                wind = changeWind(wind, difficulty)

            if turn == 1:
                turn = 2
            else:
                turn = 1

        if not showGameOverScreen(winSurface, p1name, p1score, p2name, p2score):
            settings = None # the player chose S, so ask the settings again

def run():
    """Starts the game with the options typed on the command line (-f for fullscreen, -m for no sound). The
    gorillapy command and python -m gorillapy both start here."""
    args = parse_args()
    main(fullscreen=args.fullscreen, mute=args.mute)

if __name__ == '__main__':
    run()


"""Makes the screenshots in the screenshots folder, using the real game without a window or sound.

Run it from the project folder:

    python3 tools/make_screenshots.py

It saves three pictures, enlarged exactly 2x (1280x700) so they stay sharp:
  screenshots/opponent.png   the settings screen, asking its first question
  screenshots/settings.png   the settings screen, with every question answered
  screenshots/gameplay.png   PC-Kong's banana in mid-flight, on Hard against Stormy wind

The settings are typed in with pretend key presses, and the round is made from a fixed seed, so running it again
gives the same pictures (unless the game itself changed). Use --seed to try another skyline.
"""

import argparse, os, random, sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy') # no window
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy') # no sound
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import pygame
import gorillapy as g

SCALE = 2
OUTPUT_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'screenshots')
COMPUTER_LEVEL = 3   # Hard
WIND_LEVEL = 4       # Stormy
GRAVITY = 9.8


def save(surface, name):
    path = os.path.join(OUTPUT_FOLDER, name)
    pygame.image.save(pygame.transform.scale(surface, (g.SCR_WIDTH * SCALE, g.SCR_HEIGHT * SCALE)), path)
    print('Saved %s' % os.path.normpath(path))

def keysFor(text):
    """The key presses that type text, as (key, character) pairs."""
    return [(pygame.K_RETURN, '\r') if character == '\n' else (ord(character.lower()), character) for character in text]

def typeKeysWhileWaiting(keys):
    """Makes the game's screen updates press the next key whenever no key is waiting, as if someone were typing."""
    realUpdate = g.updateScreen
    def updateAndType():
        realUpdate()
        if keys and not pygame.event.peek(pygame.KEYDOWN):
            key, character = keys.pop(0)
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=character))
    g.updateScreen = updateAndType
    return realUpdate

def makeSettingsScreenshot(canvas):
    answers = ('1\n'                     # play against the computer
               'Player 1\n'              # your name
               'PC-Kong\n'               # the computer's name
               '%d\n' % COMPUTER_LEVEL +  # computer level
               '%d\n' % WIND_LEVEL +      # wind
               '3\n'                     # points
               '9.8\n'                   # gravity
               'p')                      # play
    realUpdate = typeKeysWhileWaiting(keysFor(answers))
    updateAndType = g.updateScreen
    def saveFirstQuestion():
        g.updateScreen = updateAndType # only the first update is saved, when the first question has just appeared
        save(canvas, 'opponent.png')
        updateAndType()
    g.updateScreen = saveFirstQuestion
    try:
        g.showSettingsScreen(canvas) # the screen stays drawn after it returns
    finally:
        g.updateScreen = realUpdate
    save(canvas, 'settings.png')

def makeGameplayScreenshot(canvas, seed):
    random.seed(seed)
    skylineSurf, gorPos = g.makeRound()
    wind = g.getWind(WIND_LEVEL)
    side = 1 # PC-Kong plays on the left
    names = ('PC-Kong', 'Player 1')

    # Draw the playing field the way main() does at the start of a turn.
    canvas.blit(skylineSurf, (0, 0))
    g.drawGorilla(canvas, gorPos[0][0], gorPos[0][1], 0)
    g.drawGorilla(canvas, gorPos[1][0], gorPos[1][1], 0)
    g.drawWind(canvas, wind, WIND_LEVEL)
    g.drawSun(canvas)
    g.displayScore(canvas, 0, 0)

    # PC-Kong chooses its throw and types it in.
    memory = g.newComputerRound(COMPUTER_LEVEL)
    shot = g.computerShot(memory, COMPUTER_LEVEL, side, wind, GRAVITY, gorPos[0], gorPos[1], skylineSurf)
    angle, velocity = g.getShot(canvas, names[0], names[1], side, shot, WIND_LEVEL, COMPUTER_LEVEL)

    # Pick the frame where the banana is closest to halfway between the gorillas, out of the frames where it's below
    # the text at the top of the screen, then take the picture when plotShot() shows that frame.
    frames = list(g.bananaFlight(angle, velocity, side, wind, GRAVITY, gorPos[0], gorPos[1], g.makeSkyMask(skylineSurf)))
    halfway = (gorPos[0][0] + gorPos[1][0]) / 2.0
    visible = [i for i in range(len(frames) - 1) if frames[i][1] > 60] or list(range(len(frames)))
    chosen = min(visible, key=lambda i: abs(frames[i][0] - halfway))
    target = 2 + chosen + 1 # plotShot() updates the screen twice (the throwing arm) before the first banana frame
    realUpdate = g.updateScreen
    count = [0]
    def updateAndCapture():
        realUpdate()
        count[0] += 1
        if count[0] == target:
            save(canvas, 'gameplay.png')
    g.updateScreen = updateAndCapture
    try:
        result = g.plotShot(canvas, skylineSurf, angle, velocity, side, wind, GRAVITY, gorPos[0], gorPos[1], WIND_LEVEL, COMPUTER_LEVEL, names[0], names[1])
    finally:
        g.updateScreen = realUpdate
    print('  (seed %d: angle %d, velocity %d, wind %d, %d banana frames, ended with: %s)' % (
        seed, shot[0], shot[1], wind, len(frames), result))

def main():
    parser = argparse.ArgumentParser(description='Make the screenshots for the README.')
    parser.add_argument('--seed', type=int, default=3, help='which skyline and throw to show (default 3)')
    args = parser.parse_args()

    g.time.sleep = lambda seconds: None # skip the animation pauses
    g.COMPUTER_TYPING_DELAY = 0
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    canvas = g.setupDisplay(False)
    makeSettingsScreenshot(canvas)
    makeGameplayScreenshot(canvas, args.seed)

if __name__ == '__main__':
    main()

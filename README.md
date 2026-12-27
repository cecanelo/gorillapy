# gorillapy

Gorilla.py is a Python &amp; Pygame remake of the classic QBasic game, GORILLA.BAS. This Python version plays the original's PC speaker sounds (run it with `--mute` to turn them off).

This repository is a fork of [Al Sweigart's gorillapy](https://github.com/asweigart/gorillapy). It adds:
- a computer opponent
- wind levels
- sound
- fullscreen.

![The settings screen asking for the opponent: 1 for the computer or 2 for another person](screenshots/opponent.png)

![The settings screen, set up for a game against the computer on Hard with Stormy wind](screenshots/settings.png)

![PC-Kong's banana in mid-flight, with the computer level and wind level at the top and the wind arrow at the bottom](screenshots/gameplay.png)

## Running it

```
git clone https://github.com/cecanelo/gorillapy.git
cd gorillapy
pip install -e .

gorillapy                  # in a window
gorillapy -f               # fullscreen
gorillapy -m               # without sound
```

`python -m gorillapy` works too, with the same options. It needs Python 3.9 or newer, pygame and numpy (`pip install -e .` installs them). Note that `pip install gorillapy` installs the original version from PyPI, without the changes in this fork.

## Playing

Hit the other gorilla with your banana to score a point. If you hit your own gorilla, the other player gets the point. The first player to reach the points to win takes the game.

The settings screen asks one question at a time, with the choices for the current question at the bottom (press Enter to take the default):

- **Opponent:** 1 to play against the computer (the default) or 2 for a two-player game. Against the computer, a coin toss decides which side it plays on.
- **Names:** the computer is called PC-Kong unless you give it another name.
- **Computer level:** Easy, Medium, Hard or Random.
- **Wind:** No wind, Steady (the same wind for the whole round), Gusty (it changes a little between throws), Stormy (it can change a lot) or Random. The wind arrow and its strength are shown at the bottom of the screen.
- **Random** picks one of the levels at the start of each game, also when you play again. The level it picked is shown at the top of the screen.
- **Points to win:** how many points win the game.
- **Gravity:** from 0.1 to 100. 9.8 is Earth's, 3.7 is Mars's and 1.6 is the Moon's.

After the last question, press **P** to play or **V** to watch the intro first.

On your turn, type an angle (up to 360) and a velocity (up to 300), each followed by Enter. Angles are measured from your own side, so both players aim the same way. The computer level and the wind level are shown at the top of the screen.

A banana can fly above the top of the screen and come back down. If it flies past a side edge, the throw is over, unless the wind will blow it back. While it's out of sight, a small arrow at the edge of the screen shows where it is. "Out of bounds!" appears when the banana goes out too high up for you to see.

When a game ends, press **P** to play again with the same settings, **S** to change the settings, or **Esc** to quit. Esc works on the other screens and during play too. It always asks first: press **Y** to quit or **N** to carry on.

## What's new in this fork

- **Computer opponent.** Before each throw, the computer tries many throws with the game's own physics and picks one that would hit. Then it spoils its aim with a random error. The error shrinks after each miss, so it homes in on you, and it grows again when the wind changes. Each level has its own first-throw accuracy, homing-in speed and sensitivity to wind, and Random picks a level for each game.
- **Wind levels.** No wind, Steady, Gusty and Stormy, or a random one for each game, with the wind's strength shown as a number next to the arrow.
- **Sound.** The original PC speaker music and sound effects, played from the QBasic `PLAY` strings.
- **Sharp fullscreen.** The 640x350 picture is enlarged by a whole number (2x on a 1366x768 screen), so text and graphics stay crisp.
- **Banana arrow.** While a banana is out of sight but still in play, a small arrow at the edge of the screen shows where it is.
- **Round winner.** After a hit, the winner's name is highlighted and a message says who won the round.
- **Play again** with the same settings from the game-over screen.
- **Quit question.** Esc asks Y/N before quitting, and now works on the settings screen too. After N, the game carries on where it was.
- **Fairer skylines.** There is always a building between the gorillas, so a fast, flat throw can't hit straight across.
- **Fixes.** The gravity setting now takes effect, the typed angle and velocity are erased properly, Shift or arrow keys no longer crash the input prompts, a fast banana can no longer pass through buildings or gorillas between two frames, a banana that flies past a side edge stays in play if the wind will blow it back, a throw now starts from the gorilla's hand, and a passing banana no longer leaves holes in the players' names. The number pad works, Esc works even while a banana is flying, and keys pressed during a throw no longer end up in the next player's angle.

## Changing how the game plays

The settings are at the top of [src/gorillapy/__init__.py](src/gorillapy/__init__.py), each with a comment explaining it:

| Setting | What it controls |
|---|---|
| `DIFFICULTIES` | The wind levels: starting strength, how much the wind changes between throws, its limit, and whether its strength is shown. |
| `COMPUTER_LEVELS` | The computer levels: first-throw accuracy with no wind (`firstThrowHitRate`, `aimError`), how much a wind spoils the first throw (`windAimPenalty`), homing-in speed (`errorShrink`) and how much wind changes set it back (`windSetback`). |
| `COMPUTER_MAX_ERROR`, `COMPUTER_SAFE_AIM` | The most a single computer throw can be off, and the angles and velocities it prefers. They keep it from making absurd throws. |
| `COMPUTER_DEFAULT_NAME`, `COMPUTER_TYPING_DELAY` | The computer's name and how fast it types. |
| `MAX_VELOCITY` | The fastest velocity a player can type (300). The computer keeps to it too. |
| `MAX_ANGLE` | The biggest angle a player can type (360). |
| `MIN_GRAVITY`, `MAX_GRAVITY` | The weakest and strongest gravity the settings screen accepts (0.1 and 100). |
| `BANANA_FRAME_TIME` | How many seconds each step of a banana's flight takes (0.02). Smaller makes bananas fly faster. |
| `OUT_OF_BOUNDS_TEXT`, `OUT_OF_BOUNDS_PAUSE` | The message shown when a banana goes out past a side edge while it's too high to be seen, and how many seconds it stays. |
| `SHOW_BANANA_ARROW` | Whether an arrow at the edge of the screen follows a banana that is out of sight but still in play. |
| `SHOW_SHOT_VALUES` | Whether the typed angle and velocity stay on screen during the throw. |
| `BLOCK_LINE_OF_SIGHT` | Whether skylines with a clear line between the gorillas are redrawn. |
| `SOUND_VOLUME` | How loud the sound is, from 0 to 1. |

## Tests

Run the automated tests from the project folder. They open no window and make no sound:

```
python3 -m unittest discover -s tests -v
```

## Original QBasic source code

The original GORILLA.BAS is in [original/GORILLA.BAS](original/GORILLA.BAS).

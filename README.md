# gorillapy

Gorilla.py is a Python &amp; Pygame remake of the classic QBasic game, GORILLA.BAS. This Python version plays the original's PC speaker sounds (run it with `--mute` to turn them off).

From [Wikipedia](https://en.wikipedia.org/wiki/Gorillas_(video_game)):

    Gorillas, also known under the source code's file name GORILLA.BAS, is a video game first distributed with MS-DOS 5 and published in 1990 by Microsoft. It is a turn-based artillery game. With allusions to King Kong, the game consists of two gorillas throwing explosive bananas at each other above a city skyline. The players can adjust the angle and velocity of each throw. 

This repository is a fork of [Al Sweigart's gorillapy](https://github.com/asweigart/gorillapy). It adds:
- a computer opponent
- wind levels
- sound
- fullscreen 
- tools for tuning the computer player.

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

The settings screen asks one question at a time, with the choices for the current question at the bottom (press Enter to take the default):

- **Opponent:** another person or the computer. Against the computer, a coin toss decides which side it plays on.
- **Names:** the computer is called PC-Kong unless you give it another name.
- **Computer level:** Easy, Medium or Hard.
- **Wind:** No wind, Steady (the same wind for the whole round), Gusty (it changes a little between throws) or Stormy (it can change a lot). The wind arrow and its strength are shown at the bottom of the screen.
- **Points to win:** how many points win the game.
- **Gravity:** 9.8 is Earth's, 3.7 is Mars's and 1.6 is the Moon's.

On your turn, type an angle and a velocity, each followed by Enter. Angles are measured from your own side, so both players aim the same way. The computer level and the wind level are shown at the top of the screen.

When a game ends, press **P** to play again with the same settings, **S** to change the settings, or **Esc** to quit. Esc also quits during play; while you're typing a settings answer, it starts that answer again.

## What's new in this fork

- **Computer opponent.** Before each throw, the computer tries many throws with the game's own physics and picks one that would hit. Then it spoils its aim with a random error. The error shrinks after each miss, so it homes in on you, and it grows again when the wind changes. Each level has its own first-throw accuracy, homing-in speed and sensitivity to wind.
- **Wind levels.** No wind, Steady, Gusty and Stormy, with the wind's strength shown as a number next to the arrow.
- **Sound.** The original PC speaker music and sound effects, played from the QBasic `PLAY` strings.
- **Sharp fullscreen.** The 640x350 picture is enlarged by a whole number (2x on a 1366x768 screen), so text and graphics stay crisp.
- **Play again** with the same settings from the game-over screen.
- **Fairer skylines.** There is always a building between the gorillas, so a fast, flat throw can't hit straight across.
- **Fixes.** The gravity setting now takes effect, the typed angle and velocity are erased properly, and Shift or arrow keys no longer crash the input prompts.

## Changing how the game plays

The settings are at the top of [src/gorillapy/__init__.py](src/gorillapy/__init__.py), each with a comment explaining it:

| Setting | What it controls |
|---|---|
| `DIFFICULTIES` | The wind levels: starting strength, how much the wind changes between throws, its limit, and whether its strength is shown. |
| `COMPUTER_LEVELS` | The computer levels: first-throw accuracy with no wind (`firstThrowHitRate`, `aimError`), how much a wind spoils the first throw (`windAimPenalty`), homing-in speed (`errorShrink`) and how much wind changes set it back (`windSetback`). |
| `COMPUTER_DEFAULT_NAME`, `COMPUTER_TYPING_DELAY` | The computer's name and how fast it types. |
| `SHOW_SHOT_VALUES` | Whether the typed angle and velocity stay on screen during the throw. |
| `BLOCK_LINE_OF_SIGHT` | Whether skylines with a clear line between the gorillas are redrawn. |
| `SOUND_VOLUME` | How loud the sound is, from 0 to 1. |

## Tools for tuning the computer player

Run these from the project folder. They play without a window or sound and show their progress.

```
python3 tools/calibrate_computer.py              # works out aimError from each level's firstThrowHitRate
python3 tools/simulate_games.py --quick          # computer-vs-computer games, 50 rounds per combination
python3 tools/simulate_games.py                  # 300 rounds per combination
python3 tools/simulate_games.py --rounds 1000 --no-matchups --seed 1 2 3 --csv notebooks/simulation_results.csv
```

`calibrate_computer.py` prints lines to copy into `COMPUTER_LEVELS`. `simulate_games.py` plays every combination of computer level and wind level on the same skylines, saves one line per round to a CSV file (with the settings used in a matching `_settings.json` file), and prints a summary: how many throws each level needs, whether the levels meet their targets, and win rates between levels (leave them out with `--no-matchups`). If the CSV file already exists, new seeds are added to it, as long as the game's settings haven't changed; `--replace` starts it over. The [notebooks](notebooks) folder holds the simulation results.

The screenshots above are made by `python3 tools/make_screenshots.py`, which plays a set-up game without a window; run it again after changing the screens.

## Original QBasic source code

The original GORILLA.BAS is in [original/GORILLA.BAS](original/GORILLA.BAS).

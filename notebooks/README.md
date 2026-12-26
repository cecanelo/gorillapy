# Calibrating and simulating the computer player

This folder holds simulation results for the computer player. The tools that calibrate and simulate it are in [tools](../tools). They use the game's own code, play without a window or sound, and show their progress.

Run every command from the project folder, not from this one.

## Calibrating the aim

```
python3 tools/calibrate_computer.py
```

Each computer level has a `firstThrowHitRate`: how often it should hit with its first throw of a round when there is no wind. This tool works out the `aimError` that gives that rate, and prints lines to copy into `COMPUTER_LEVELS` in [src/gorillapy/\_\_init\_\_.py](../src/gorillapy/__init__.py). Run it again after changing a `firstThrowHitRate`.

## Simulating games

```
python3 tools/simulate_games.py --quick          # 50 rounds per combination
python3 tools/simulate_games.py                  # 300 rounds per combination
python3 tools/simulate_games.py --rounds 1000 --no-matchups --seed 1 2 3 --csv notebooks/simulation_results.csv
```

The computer plays every combination of computer level and wind level on the same skylines. The tool saves one line per round to a CSV file, with the settings used in a matching `_settings.json` file. It then prints a summary: how many throws each level needs, whether the levels meet their targets, and the win rates between levels. `--no-matchups` leaves out the games between levels.

If the CSV file already exists, new seeds are added to it, as long as the computer and wind settings haven't changed. `--replace` starts the file over.

**Use `--replace` after changing how bananas fly.** The tool only compares settings, so it can't tell that the flight rules are different, and it would mix old and new results.

## The results in this folder

- [simulation_results.csv](simulation_results.csv) and [simulation_results_settings.json](simulation_results_settings.json): 1,000 rounds for each combination with each of seeds 1, 2 and 3, without matchups. They were made on 25 December 2026, before bananas blown back over a side edge stayed in play, so start this file over with `--replace` instead of adding seeds to it.

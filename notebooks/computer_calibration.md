# The computer player: levels, calibration and simulation

This document explains how the computer's difficulty levels are set up, how they work and how they were calibrated. It then describes the tools that calibrate and simulate them.

## How the levels are set up

There is one computer player, and all three levels aim the same way. They differ only in how much the aim is spoiled afterwards, and in how that error changes during a round. The values are in `COMPUTER_LEVELS` in [src/gorillapy/\_\_init\_\_.py](../src/gorillapy/__init__.py):

| Setting | Easy | Medium | Hard | What it controls |
|---|---|---|---|---|
| `firstThrowHitRate` | 0.10 | 0.20 | 0.40 | Target share of first throws that hit, with no wind |
| `aimError` | 12.9 | 7.3 | 3.7 | Size of the random error that gives that share |
| `windAimPenalty` | 0.6 | 0.5 | 0.4 | How much wind spoils the first throw of a round |
| `errorShrink` | 0.86 | 0.80 | 0.55 | How much error remains after a miss (lower learns faster) |
| `windSetback` | 0.05 | 0.08 | 0.30 | How much a change of wind makes the error grow again |

Four more settings apply to all levels: `COMPUTER_SHRINK_VARIATION` (0.15), `COMPUTER_MIN_AIM_ERROR` (0.5), `COMPUTER_MAX_ERROR` (1.5) and `COMPUTER_SAFE_AIM` (angles from 25 to 70 degrees, and velocities up to 130 on Earth).

The last two keep the computer from making absurd throws. The results below were measured with them, except where the text says otherwise.

## How a throw works

### 1. Find the best throw

The computer tries many throws with the game's own physics, using the current wind, gravity and skyline. It first tries angles from 10 to 85 degrees in steps of 3, and velocities from 4 to 300 in steps of 4. From the throws that hit, it picks one surrounded by other hits, so that a small error can still hit. It then refines that choice to whole numbers.

Very flat, very steep and very fast throws are only picked if no other throw hits (`COMPUTER_SAFE_AIM`), because a small error makes them land far away. The velocity limit goes up and down with gravity.

If no throw hits, it picks the one that lands nearest the other gorilla, which usually blasts a hole in the building in the way.

This step has no randomness and is the same for every level.

### 2. Spoil it

Two random numbers are drawn from a bell curve. The angle moves by `aimError` degrees times the first, and the velocity by `aimError` percent times the second. Neither number counts for more than 1.5, up or down (`COMPUTER_MAX_ERROR`), so no throw is absurdly far off. Both are rounded to whole numbers, as a player has to type them.

### 3. Adjust the error during the round

The error gets smaller after each miss, and wind can make it bigger. [The other settings](#the-other-settings) explains how. A new round starts again at full size.

## How the levels were calibrated

Two sets of targets were chosen by the author as a matter of judgment. They are not derived from data or from measurements of human players:

| Level | First-throw hit rate, no wind | Should hit within, no wind |
|---|---|---|
| Easy | 10% | 15 throws |
| Medium | 20% | 8 throws |
| Hard | 40% | 4 throws |

The hit rates are what the aim error is calculated from. The throw limits are what the simulations are checked against, in at least 90% of rounds.

### The aim error

Only `aimError` is calculated. For each level's first-throw hit rate, [tools/calibrate_computer.py](../tools/calibrate_computer.py) finds the error that produces it:

1. It makes 200 test rounds with the game's own skylines: no wind, Earth gravity, and the computer on a random side.
2. It finds the best throw for each round, and draws 20 pairs of random numbers for it.
3. For a given `aimError`, it applies those errors to the best throws and counts the hits (4,000 throws).
4. It halves the search range (0.5 to 60) 20 times until it finds the error that gives the wanted hit rate, rounded to one decimal.

Every error size is tested with the same rounds and the same random numbers, so the differences come from the error size and not from luck.

### Checking the current values

The results depend on which test rounds are drawn. With seeds 1 to 4, the tool suggests these values with the current code:

| Level | In the game | Suggested by seeds 1 to 4 |
|---|---|---|
| Easy | 12.9 | 13.4 to 14.2 |
| Medium | 7.3 | 7.4 to 8.0 |
| Hard | 3.7 | 3.8 to 4.0 |

The values in the game are slightly below these, so the computer hits a little more often than its targets. They were kept because the difference is small, and bigger errors would make its throws wilder.

Before `COMPUTER_MAX_ERROR` and `COMPUTER_SAFE_AIM` were added, we also measured the hit rate of the values in the game, over five sets of 200 rounds with 50 throws each:

| Level | Target | Average | Range over the five sets |
|---|---|---|---|
| Easy | 10% | 10.5% | 9.7% to 11.3% |
| Medium | 20% | 20.5% | 19.4% to 21.9% |
| Hard | 40% | 40.3% | 38.2% to 43.2% |

All three were close to their targets. In the newer simulation [below](#results-with-these-values), they hit with 11%, 22% and 39% of first throws. In the older measurements, even with the smallest error allowed (0.5), the computer hit with only 92% to 95% of first throws.

The calibration covers only the first throw, with no wind and Earth gravity. Hit rates on other planets have not been calibrated.

### The other settings

`aimError` sets how wild a level starts. The other settings decide what happens to that error afterwards. A bigger error means throws scatter further from the best throw.

#### `errorShrink`: learning from misses

After each miss, the error is multiplied by `errorShrink`, so the next throw is likely to land closer. A lower value means faster learning. These are typical errors with no wind:

| Level | `errorShrink` | First throw | After 1 miss | After 2 | After 3 | After 4 |
|---|---|---|---|---|---|---|
| Easy | 0.86 | 12.9 | 11.1 | 9.5 | 8.2 | 7.1 |
| Medium | 0.80 | 7.3 | 5.8 | 4.7 | 3.7 | 3.0 |
| Hard | 0.55 | 3.7 | 2.0 | 1.1 | 0.6 | 0.5 |

The actual pace varies. Each miss uses a random number up to 0.15 above or below `errorShrink` (`COMPUTER_SHRINK_VARIATION`), so two rounds at the same level do not play alike. The error never drops below 0.5 (`COMPUTER_MIN_AIM_ERROR`), so even Hard can miss.

#### `windSetback`: losing ground when the wind changes

In Gusty and Stormy wind, the wind changes between throws. Before each throw after its first, the computer multiplies its error by `1 + windSetback x change`, where the change is how far the wind has moved since its own last throw. This undoes some of what it learned. For a change of 3:

| Level | `windSetback` | The error grows by |
|---|---|---|
| Easy | 0.05 | 15% |
| Medium | 0.08 | 24% |
| Hard | 0.30 | 90% |

The error can grow back no further than the level's `aimError`. Hard has the largest setback because it learns so fast: without it, wind would hardly slow Hard down.

#### `windAimPenalty`: guessing the wind on the first throw

On the first throw of a round, the error is `aimError x (1 + windAimPenalty x wind strength / 15)`, where 15 is the strongest wind possible. The computer's search already knows the exact wind, so this penalty stands in for the guess a player has to make.

| Level | `windAimPenalty` | No wind | Wind 5 | Wind 15 |
|---|---|---|---|---|
| Easy | 0.6 | 12.9 | 15.5 | 20.6 |
| Medium | 0.5 | 7.3 | 8.5 | 11.0 |
| Hard | 0.4 | 3.7 | 4.2 | 5.2 |

The penalty applies to the first throw only. After a miss, the error shrinks from the plain `aimError`.

### How these values were tuned

No tool calculates these settings. They were tuned by changing them, simulating games with [tools/simulate_games.py](../tools/simulate_games.py) and comparing the results. The aims were:

- **No fixed number of throws.** Any throw can hit or miss. The levels differ in how quickly they tend to home in.
- **A limit in calm conditions.** With no wind, Easy, Medium and Hard should hit within 15, 8 and 4 throws respectively, in at least 90% of rounds.
- **Wind should matter.** Stormy wind should need at least 25% more throws on average than no wind, at every level.

How the values got to where they are:

1. **Homing in.** All levels first shared one `errorShrink` of 0.75. Each level then got its own, and the shrink was made random from miss to miss.
2. **Wind setback.** At first, wind barely affected the computer, because it aims with the current wind before every throw. `windSetback` was added to change that.
3. **Hard level.** Its limit was relaxed from 3 throws to 4, its first-throw target ended at 40% and its `errorShrink` at 0.55. That homed in so fast that wind hardly slowed it, so its `windSetback` was raised from 0.08 to 0.30. Easy's `errorShrink` went from 0.82 to 0.86, and Medium's `windSetback` from 0.06 to 0.08.
4. **Wind on the first throw.** `windAimPenalty` was added last, and `aimError` was then recalibrated with no wind.

### Results with these values

A simulation of the current code (900 rounds for each level and wind: 300 with each of seeds 1, 2 and 3) meets both goals:

| Level | First-throw hits, no wind | Average throws, no wind | Hit within the limit | Extra throws in Stormy wind |
|---|---|---|---|---|
| Easy | 11% | 5.8 | 96.3% within 15 | +48% |
| Medium | 22% | 3.6 | 94.0% within 8 | +58% |
| Hard | 39% | 2.0 | 96.1% within 4 | +51% |

In these rounds, the computer throws until it hits a gorilla that never throws back.

**Known problem:** in 14 of the 2,700 Steady wind rounds (on 6 skylines), the computer hadn't hit after 100 throws, when the simulation stops. This didn't happen in any other wind level. It also happened before the last two settings were added. The cause hasn't been found yet.

To repeat this run:

```
python3 tools/simulate_games.py --rounds 300 --seed 1 2 3 --matchup-winds all --csv new_results.csv
```

### Matchups between levels

The same run also had the levels play each other in every wind level, with 900 rounds for each pairing and wind. The levels swap sides every round. This is the share of rounds won by the first level named:

| Matchup | No wind | Steady | Gusty | Stormy |
|---|---|---|---|---|
| Easy against Medium | 31% | 28% | 34% | 33% |
| Easy against Hard | 14% | 12% | 17% | 17% |
| Medium against Hard | 27% | 27% | 31% | 32% |

The left player always throws first, which is an advantage. Between two computers of the same level, the left side won:

| Matchup | No wind | Steady | Gusty | Stormy |
|---|---|---|---|---|
| Easy against Easy | 54% | 53% | 52% | 52% |
| Medium against Medium | 56% | 57% | 53% | 55% |
| Hard against Hard | 65% | 64% | 59% | 60% |

Each figure is accurate to about 3 percentage points either way, so small differences between wind levels may be chance. The advantage of throwing first is largest on Hard, where rounds are shortest. Neither calibration goal uses the matchups.

## Running the tools

The tools are in [tools](../tools). They use the game's own code, play without a window or sound, and show their progress. Run every command from the project folder.

### Calibrating the aim

```
python3 tools/calibrate_computer.py
```

This prints lines to copy into `COMPUTER_LEVELS` in [src/gorillapy/\_\_init\_\_.py](../src/gorillapy/__init__.py). Run it again after changing a `firstThrowHitRate`, `COMPUTER_MAX_ERROR` or `COMPUTER_SAFE_AIM`.

### Simulating games

```
python3 tools/simulate_games.py --quick          # 50 rounds per combination
python3 tools/simulate_games.py                  # 300 rounds per combination
python3 tools/simulate_games.py --rounds 1000 --no-matchups --seed 1 2 3 --csv new_results.csv
```

The computer plays every combination of computer level and wind level on the same skylines. The tool saves one line per round to a CSV file, with the settings used in a matching `_settings.json` file. It then prints a summary: how many throws each level needs, whether the levels meet their targets, and the win rates between levels. `--no-matchups` leaves out the games between levels.

If the CSV file already exists, new seeds are added to it, as long as the computer and wind settings haven't changed. `--replace` starts the file over.

**Use `--replace` after changing how bananas fly.** The tool only compares settings, so it can't tell that the flight rules are different, and it would mix old and new results.

### The results in this folder

- [simulation_results.csv](simulation_results.csv): one line per round, for 300 rounds of every combination with each of seeds 1, 2 and 3 (32,400 rounds). The results and matchup tables above come from this file.
- [simulation_results_settings.json](simulation_results_settings.json): the game settings and options used for that run.
- [simulation_summary.txt](simulation_summary.txt): the summary the tool printed at the end of that run.

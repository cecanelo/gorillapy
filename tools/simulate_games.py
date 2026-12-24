"""Plays computer-against-computer games without a window or sound, to show how the computer levels and the wind
difficulties play.

Run it from the project folder:

    python3 tools/simulate_games.py            # 300 rounds for each combination
    python3 tools/simulate_games.py --quick    # 50 rounds, for a fast look while tuning
    python3 tools/simulate_games.py --rounds 1000 --matchup-winds all   # matchups in every wind level too

Everything uses the game's own code (throws, craters, wind changes); only the animation pauses are skipped. Every
combination replays the same skylines and starting winds (made from the seed), so differences between combinations
come from the settings and not from luck.

Two kinds of games are played:
  Solo rounds:  one computer throws at a gorilla that never throws back, until it hits. The wind still changes
                twice between its throws, as it would during the other player's turn. This measures how many throws
                each computer level needs, for every wind difficulty.
  Matchups:     computer levels play each other at the default wind difficulty (or, with --matchup-winds all, in
                every wind level), swapping sides every round. Two computers of the same level show how much
                throwing first helps (the left side always starts).

It saves one line per round in a CSV file and prints a summary, with the checks below. Next to the CSV it saves the
settings that produced it (the computer levels, the wind levels and the run's options) in a JSON file with the same
name plus _settings.json, so the results can always be traced back to their settings.
"""

import argparse, csv, json, math, multiprocessing, os, random, sys, time

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy') # no window
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy') # no sound
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT', '1')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from progress import Progress # tools/progress.py

# What counts as "right". These are checks on the results, not game settings.
TARGET_THROWS = {1: 15, 2: 8, 3: 4}  # with no wind, each level should hit within this many throws...
TARGET_SHARE = 0.90                  # ...in at least this share of rounds
CALM_WIND = 1                        # wind difficulty used as "calm" (No wind)
HARD_WIND = 4                        # wind difficulty used as "hard" (Stormy)
WIND_SLOWDOWN = 1.25                 # hard wind should need at least 25% more throws on average than calm

GRAVITY = 9.8
MAX_SOLO_THROWS = 100   # a solo round stops here and counts as "no hit"
MAX_MATCH_THROWS = 200  # a matchup round stops here and counts as a draw
MATCHUPS = [(1, 2), (1, 3), (2, 3), (1, 1), (2, 2), (3, 3)]

g = None # the game, imported in each worker


def startWorker():
    global g
    import gorillapy
    g = gorillapy
    g.time.sleep = lambda seconds: None # skip the animation pauses
    g.setupDisplay(False)

def setUpRound(seed, roundNumber, windDifficulty):
    """The skyline, gorillas and starting wind of a round. The same seed and round number always give the same
    skyline and gorillas, and the same starting wind for Steady, Gusty and Stormy wind (No wind has none)."""
    random.seed(seed * 100003 + roundNumber)
    skylineSurf, gorPos = g.makeRound() # the game's own skylines, so the same rules apply
    wind = g.getWind(windDifficulty)
    side = random.choice([1, 2])
    return skylineSurf, gorPos, wind, side

def throw(memory, level, side, wind, skylineSurf, gorPos):
    angle, velocity = g.computerShot(memory, level, side, wind, GRAVITY, gorPos[0], gorPos[1], skylineSurf)
    return g.plotShot(g.GAME_CANVAS, skylineSurf, angle if side == 1 else 180 - angle, velocity, side, wind, GRAVITY, gorPos[0], gorPos[1])

def playSolo(seed, roundNumber, level, windDifficulty):
    skylineSurf, gorPos, wind, side = setUpRound(seed, roundNumber, windDifficulty)
    random.seed((seed * 100003 + roundNumber) * 10 + level) # the computer's own luck: the same for every wind difficulty
    target = 'gorilla2' if side == 1 else 'gorilla1'
    memory = g.newComputerRound(level)
    outcome = 'no hit'
    for throws in range(1, MAX_SOLO_THROWS + 1):
        result = throw(memory, level, side, wind, skylineSurf, gorPos)
        if result == target:
            outcome = 'hit'
            break
        if result.startswith('gorilla'):
            outcome = 'hit itself'
            break
        g.computerMissed(memory, level)
        wind = g.changeWind(g.changeWind(wind, windDifficulty), windDifficulty) # this throw, then the other player's turn
    return {'kind': 'solo', 'seed': seed, 'round': roundNumber, 'windDifficulty': windDifficulty, 'level': level,
            'side': side, 'throws': throws, 'outcome': outcome}

def playMatch(seed, roundNumber, levelA, levelB, windDifficulty):
    skylineSurf, gorPos, wind, side = setUpRound(seed, roundNumber, windDifficulty)
    random.seed((seed * 100003 + roundNumber) * 10 + 7)
    leftLevel, rightLevel = (levelA, levelB) if roundNumber % 2 == 0 else (levelB, levelA)
    levels = {1: leftLevel, 2: rightLevel}
    memories = {1: g.newComputerRound(leftLevel), 2: g.newComputerRound(rightLevel)}
    turn, winnerSide = 1, None
    for throws in range(1, MAX_MATCH_THROWS + 1):
        result = throw(memories[turn], levels[turn], turn, wind, skylineSurf, gorPos)
        if result in ('gorilla1', 'gorilla2'):
            winnerSide = 2 if result == 'gorilla1' else 1
            break
        g.computerMissed(memories[turn], levels[turn])
        wind = g.changeWind(wind, windDifficulty)
        turn = 3 - turn
    return {'kind': 'match', 'seed': seed, 'round': roundNumber, 'windDifficulty': windDifficulty,
            'leftLevel': leftLevel, 'rightLevel': rightLevel, 'throws': throws,
            'outcome': 'draw' if winnerSide is None else ('left wins' if winnerSide == 1 else 'right wins')}

def playTask(task):
    if task[0] == 'solo':
        return playSolo(*task[1:])
    return playMatch(*task[1:])


# Summary helpers.

def share(count, total):
    """A share with its 95% range (Wilson interval), as percentages."""
    if total == 0:
        return 0.0, 0.0, 0.0
    p, z = count / float(total), 1.96
    centre = (p + z * z / (2 * total)) / (1 + z * z / total)
    spread = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
    return 100 * p, 100 * (centre - spread), 100 * (centre + spread)

def percentile(sortedValues, fraction):
    return sortedValues[max(int(math.ceil(fraction * len(sortedValues))) - 1, 0)]

def throwsCounted(row):
    """Throws needed to hit; a round with no hit counts as one more than the limit."""
    return row['throws'] if row['outcome'] == 'hit' else MAX_SOLO_THROWS + 1

def summarise(rows, g, roundsPerCombination):
    levels = sorted(g.COMPUTER_LEVELS)
    winds = sorted(g.DIFFICULTIES)
    name = lambda level: g.COMPUTER_LEVELS[level]['name']
    solo = {}
    for row in rows:
        if row['kind'] == 'solo':
            solo.setdefault((row['level'], row['windDifficulty']), []).append(row)

    print('\nSOLO ROUNDS: throws a computer level needs to hit (%d rounds each)\n' % roundsPerCombination)
    print('%-7s %-10s %11s %8s %7s %12s %6s %8s %11s' % ('Level', 'Wind', 'First throw', 'Average', 'Median',
                                                       '90% hit by', 'Worst', 'No hit', 'Hit itself'))
    for level in levels:
        for wind in winds:
            roundRows = solo.get((level, wind), [])
            counted = sorted(throwsCounted(r) for r in roundRows if r['outcome'] != 'hit itself')
            if not counted:
                continue
            firstThrow = sum(1 for r in roundRows if r['outcome'] == 'hit' and r['throws'] == 1)
            print('%-7s %-10s %10.0f%% %8.1f %7d %12d %6s %8d %11d' % (
                name(level), g.DIFFICULTIES[wind]['name'], 100.0 * firstThrow / len(roundRows),
                sum(counted) / float(len(counted)), percentile(counted, 0.5), percentile(counted, 0.9),
                counted[-1] if counted[-1] <= MAX_SOLO_THROWS else '-', sum(1 for r in roundRows if r['outcome'] == 'no hit'),
                sum(1 for r in roundRows if r['outcome'] == 'hit itself')))
        print()

    print('CHECK 1: with the wind set to %s, each level hits within its limit in at least %.0f%% of rounds' % (
        g.DIFFICULTIES[CALM_WIND]['name'], TARGET_SHARE * 100))
    for level in levels:
        roundRows = solo.get((level, CALM_WIND), [])
        within = sum(1 for r in roundRows if r['outcome'] == 'hit' and r['throws'] <= TARGET_THROWS[level])
        p, low, high = share(within, len(roundRows))
        verdict = 'PASS' if low >= TARGET_SHARE * 100 else ('FAIL' if high < TARGET_SHARE * 100 else 'UNCLEAR (needs more rounds)')
        print('  %-7s within %2d throws: %5.1f%% (95%% range %5.1f%% to %5.1f%%)  %s' % (
            name(level), TARGET_THROWS[level], p, low, high, verdict))

    print('\nCHECK 2: with the wind set to %s, each level needs at least %.0f%% more throws on average than with %s (same rounds compared)' % (
        g.DIFFICULTIES[HARD_WIND]['name'], (WIND_SLOWDOWN - 1) * 100, g.DIFFICULTIES[CALM_WIND]['name']))
    for level in levels:
        calm = dict((r['round'], throwsCounted(r)) for r in solo.get((level, CALM_WIND), []) if r['outcome'] != 'hit itself')
        hard = dict((r['round'], throwsCounted(r)) for r in solo.get((level, HARD_WIND), []) if r['outcome'] != 'hit itself')
        paired = [(calm[n], hard[n]) for n in sorted(set(calm) & set(hard))]
        if not paired:
            continue
        ratio = sum(h for c, h in paired) / float(sum(c for c, h in paired))
        resampler = random.Random(1)
        ratios = []
        for i in range(2000): # resample the rounds to see how much the ratio could vary
            sample = [paired[resampler.randrange(len(paired))] for j in paired]
            ratios.append(sum(h for c, h in sample) / float(sum(c for c, h in sample)))
        ratios.sort()
        low, high = ratios[50], ratios[1949]
        verdict = 'PASS' if low >= WIND_SLOWDOWN else ('FAIL' if high < WIND_SLOWDOWN else 'UNCLEAR (needs more rounds)')
        print('  %-7s %+5.0f%% more throws (95%% range %+.0f%% to %+.0f%%)  %s' % (
            name(level), (ratio - 1) * 100, (low - 1) * 100, (high - 1) * 100, verdict))

    for wind in sorted(set(r['windDifficulty'] for r in rows if r['kind'] == 'match')):
        summariseMatchups([r for r in rows if r['kind'] == 'match' and r['windDifficulty'] == wind], g, wind)

def summariseMatchups(rows, g, wind):
    name = lambda level: g.COMPUTER_LEVELS[level]['name']
    print('\nMATCHUPS with the wind set to %s: share of rounds won (sides swap every round; the left side always throws first)' % (
        g.DIFFICULTIES[wind]['name']))
    for levelA, levelB in MATCHUPS:
        matchRows = [r for r in rows if sorted((r['leftLevel'], r['rightLevel'])) == sorted((levelA, levelB))]
        if not matchRows:
            continue
        draws = sum(1 for r in matchRows if r['outcome'] == 'draw')
        if levelA == levelB:
            leftWins = sum(1 for r in matchRows if r['outcome'] == 'left wins')
            p, low, high = share(leftWins, len(matchRows))
            print('  %-6s vs %-6s: the side throwing first wins %3.0f%% (95%% range %.0f%% to %.0f%%)%s' % (
                name(levelA), name(levelB), p, low, high, ', %d draws' % draws if draws else ''))
        else:
            winsA = sum(1 for r in matchRows if (r['outcome'] == 'left wins' and r['leftLevel'] == levelA) or
                                                (r['outcome'] == 'right wins' and r['rightLevel'] == levelA))
            p, low, high = share(winsA, len(matchRows))
            print('  %-6s vs %-6s: %s wins %3.0f%% (95%% range %.0f%% to %.0f%%)%s' % (
                name(levelA), name(levelB), name(levelA), p, low, high, ', %d draws' % draws if draws else ''))

def main():
    parser = argparse.ArgumentParser(description='Play computer-against-computer games and summarise them.')
    parser.add_argument('--rounds', type=int, default=300, help='rounds for each combination (default 300)')
    parser.add_argument('--quick', action='store_true', help='50 rounds for each combination')
    parser.add_argument('--seed', type=int, default=1, help='random seed, so a run can be repeated (default 1)')
    parser.add_argument('--workers', type=int, default=multiprocessing.cpu_count(), help='CPU cores to use (default: all)')
    parser.add_argument('--csv', default='simulation_results.csv', help='where to save one line per round')
    parser.add_argument('--matchup-winds', choices=['default', 'all'], default='default',
                        help='play the matchups only in the default wind level (default), or in all of them '
                             '(about twice as long in total)')
    args = parser.parse_args()
    rounds = 50 if args.quick else args.rounds

    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
    import gorillapy as game

    matchupWinds = sorted(game.DIFFICULTIES) if args.matchup_winds == 'all' else [game.DEFAULT_DIFFICULTY]
    tasks = []
    for roundNumber in range(rounds):
        for level in sorted(game.COMPUTER_LEVELS):
            for windDifficulty in sorted(game.DIFFICULTIES):
                tasks.append(('solo', args.seed, roundNumber, level, windDifficulty))
        for windDifficulty in matchupWinds:
            for levelA, levelB in MATCHUPS:
                tasks.append(('match', args.seed, roundNumber, levelA, levelB, windDifficulty))

    print('Playing %d rounds on %d CPU cores...' % (len(tasks), args.workers))
    sys.stdout.flush()
    start = time.time()
    rows = []
    progress = Progress(len(tasks), 'Rounds played')
    progress.update(0, force=True)
    with multiprocessing.get_context('spawn').Pool(args.workers, initializer=startWorker) as pool:
        for row in pool.imap_unordered(playTask, tasks):
            rows.append(row)
            progress.update(len(rows))
    progress.finish()

    fields = ['kind', 'seed', 'round', 'windDifficulty', 'level', 'side', 'leftLevel', 'rightLevel', 'throws', 'outcome']
    rows.sort(key=lambda r: (r['kind'], r.get('level', 0), r['windDifficulty'], r['round']))
    with open(args.csv, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print('Saved every round to %s (%.0f s in total)' % (args.csv, time.time() - start))

    settingsFile = os.path.splitext(args.csv)[0] + '_settings.json'
    settings = {
        'finished': time.strftime('%Y-%m-%d %H:%M:%S'),
        'secondsTaken': round(time.time() - start),
        'run': {'rounds': rounds, 'seed': args.seed, 'matchupWinds': matchupWinds, 'gravity': GRAVITY,
                'maxSoloThrows': MAX_SOLO_THROWS, 'maxMatchThrows': MAX_MATCH_THROWS, 'matchups': MATCHUPS},
        'checks': {'targetThrows': TARGET_THROWS, 'targetShare': TARGET_SHARE, 'calmWind': CALM_WIND,
                   'hardWind': HARD_WIND, 'windSlowdown': WIND_SLOWDOWN},
        'computerLevels': game.COMPUTER_LEVELS,
        'computer': {'shrinkVariation': game.COMPUTER_SHRINK_VARIATION, 'minAimError': game.COMPUTER_MIN_AIM_ERROR,
                     'search': game.COMPUTER_SEARCH},
        'windLevels': game.DIFFICULTIES,
        'defaultWind': game.DEFAULT_DIFFICULTY,
        'blockLineOfSight': game.BLOCK_LINE_OF_SIGHT,
    }
    with open(settingsFile, 'w') as f:
        json.dump(settings, f, indent=2)
    print('Saved the settings of this run to %s' % settingsFile)

    summarise(rows, game, rounds)

if __name__ == '__main__':
    main()

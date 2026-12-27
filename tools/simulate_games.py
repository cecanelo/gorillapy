"""Plays computer-against-computer games without a window or sound, to show how the computer levels and the wind
difficulties play.

Run it from the project folder:

    python3 tools/simulate_games.py            # 300 rounds for each combination
    python3 tools/simulate_games.py --quick    # 50 rounds, for a fast look while tuning
    python3 tools/simulate_games.py --rounds 1000 --matchup-winds all   # matchups in every wind level too
    python3 tools/simulate_games.py --rounds 1000 --no-matchups --seed 1 2 3   # solo rounds only, three seeds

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

Merging: if the CSV already exists, the new rounds are added to it, and the summary covers all of them. This only
happens when the game's settings are the same as when the existing results were made, and none of the new seeds is
already in the file; otherwise the script stops before playing anything. Use --replace to start the file over.
"""

import argparse, csv, json, math, multiprocessing, os, random, sys, tempfile, time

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
    skyline, gorillas and side for the thrower, and the same starting wind for Steady, Gusty and Stormy wind (No wind
    has none)."""
    random.seed(seed * 100003 + roundNumber)
    skylineSurf, gorPos = g.makeRound() # the game's own skylines, so the same rules apply
    beforeWind = random.getstate()
    wind = g.getWind(windDifficulty)
    # The side is the next random number after the wind, and No wind uses up fewer of them than the others. So go back
    # and always draw a HARD_WIND wind before the side: that gives every wind level the same side.
    random.setstate(beforeWind)
    g.getWind(HARD_WIND)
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
        calm = dict(((r['seed'], r['round']), throwsCounted(r)) for r in solo.get((level, CALM_WIND), []) if r['outcome'] != 'hit itself')
        hard = dict(((r['seed'], r['round']), throwsCounted(r)) for r in solo.get((level, HARD_WIND), []) if r['outcome'] != 'hit itself')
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

CSV_FIELDS = ['kind', 'seed', 'round', 'windDifficulty', 'level', 'side', 'leftLevel', 'rightLevel', 'throws', 'outcome']

def modelSettings(game):
    """Everything that decides how the rounds play. Results can only be merged when all of it is the same. It goes
    through JSON, as the settings file does, so it can be compared with a saved one."""
    return json.loads(json.dumps({
        'computerLevels': game.COMPUTER_LEVELS,
        'computer': {'shrinkVariation': game.COMPUTER_SHRINK_VARIATION, 'minAimError': game.COMPUTER_MIN_AIM_ERROR,
                     'fullPenaltyWind': getattr(game, 'COMPUTER_FULL_PENALTY_WIND', None), 'search': game.COMPUTER_SEARCH,
                     'maxError': game.COMPUTER_MAX_ERROR, 'safeAim': game.COMPUTER_SAFE_AIM},
        'windLevels': game.DIFFICULTIES,
        'defaultWind': game.DEFAULT_DIFFICULTY,
        'blockLineOfSight': game.BLOCK_LINE_OF_SIGHT,
        'sameSideForEveryWind': True, # older results lack this: their No wind rounds sometimes used the other side
        'run': {'gravity': GRAVITY, 'maxSoloThrows': MAX_SOLO_THROWS, 'maxMatchThrows': MAX_MATCH_THROWS, 'matchups': MATCHUPS},
    }))

def checkCanSave(csvFile, settingsFile):
    """Makes the folder for the results if it doesn't exist, and stops the script if the results couldn't be saved
    there. Called before anything is played, so a long run is never lost. Existing files are left as they are."""
    folder = os.path.dirname(os.path.abspath(csvFile))
    try:
        os.makedirs(folder, exist_ok=True)
        for path in (csvFile, settingsFile):
            if os.path.exists(path):
                open(path, 'a').close() # only checks that it can be written
            else:
                tempfile.TemporaryFile(dir=folder).close() # only checks that a new file can be made here
    except OSError as error:
        sys.exit('The results could not be saved to %s: %s' % (csvFile, error))

def loadExisting(csvFile, settingsFile, model, seeds):
    """Reads the results already in csvFile, after checking that the new rounds can be added to them. Stops the
    script, before anything is played, if they can't."""
    def stop(message):
        sys.exit('Not adding to %s: %s\nUse --replace to start the file over, or --csv to save somewhere else.' % (csvFile, message))
    if not os.path.exists(settingsFile):
        stop('its settings file %s is missing, so it is unknown which settings made it.' % settingsFile)
    with open(settingsFile) as f:
        oldSettings = json.load(f)
    if 'runs' not in oldSettings:
        stop('it was made by an older version of this script.')
    changed = [key for key in model if oldSettings.get(key) != model[key]]
    if changed:
        stop('the game settings have changed since it was made (%s), so the results would mix two different games.' % ', '.join(changed))
    repeated = sorted(set(seeds) & set(r['seed'] for r in oldSettings['runs']))
    if repeated:
        stop('it already has the rounds of seed(s) %s. Use other seeds.' % ', '.join(map(str, repeated)))
    rows = []
    with open(csvFile, newline='') as f:
        for row in csv.DictReader(f):
            row = dict((key, value) for key, value in row.items() if value != '')
            for key in ('seed', 'round', 'windDifficulty', 'level', 'side', 'leftLevel', 'rightLevel', 'throws'):
                if key in row:
                    row[key] = int(float(row[key]))
            rows.append(row)
    return rows, oldSettings

def main():
    parser = argparse.ArgumentParser(description='Play computer-against-computer games and summarise them.')
    parser.add_argument('--rounds', type=int, default=300, help='rounds for each combination (default 300)')
    parser.add_argument('--quick', action='store_true', help='50 rounds for each combination')
    parser.add_argument('--seed', type=int, nargs='+', default=[1],
                        help='random seed, so a run can be repeated (default 1); give several, such as --seed 1 2 3, '
                             'to play the rounds once for each')
    parser.add_argument('--workers', type=int, default=multiprocessing.cpu_count(), help='CPU cores to use (default: all)')
    parser.add_argument('--csv', default='simulation_results.csv', help='where to save one line per round')
    parser.add_argument('--matchup-winds', choices=['default', 'all'], default='default',
                        help='play the matchups only in the default wind level (default), or in all of them '
                             '(about twice as long in total)')
    parser.add_argument('--no-matchups', action='store_true', help='play only the solo rounds (about a third of the time)')
    parser.add_argument('--replace', action='store_true',
                        help='overwrite the CSV if it exists, instead of adding the new rounds to it')
    args = parser.parse_args()
    if args.no_matchups and args.matchup_winds == 'all':
        parser.error('--no-matchups and --matchup-winds all contradict each other')
    seeds = sorted(set(args.seed))
    rounds = 50 if args.quick else args.rounds

    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
    import gorillapy as game

    if args.no_matchups:
        matchupWinds = []
    elif args.matchup_winds == 'all':
        matchupWinds = sorted(game.DIFFICULTIES)
    else:
        matchupWinds = [game.DEFAULT_DIFFICULTY]

    settingsFile = os.path.splitext(args.csv)[0] + '_settings.json'
    checkCanSave(args.csv, settingsFile)
    model = modelSettings(game)
    oldRows, oldSettings = [], None
    if os.path.exists(args.csv) and not args.replace:
        oldRows, oldSettings = loadExisting(args.csv, settingsFile, model, seeds)
        print('Adding to %s, which has %d rounds from seed(s) %s.' % (
            args.csv, len(oldRows), ', '.join(str(r['seed']) for r in oldSettings['runs'])))

    tasks = []
    for seed in seeds:
        for roundNumber in range(rounds):
            for level in sorted(game.COMPUTER_LEVELS):
                for windDifficulty in sorted(game.DIFFICULTIES):
                    tasks.append(('solo', seed, roundNumber, level, windDifficulty))
            for windDifficulty in matchupWinds:
                for levelA, levelB in MATCHUPS:
                    tasks.append(('match', seed, roundNumber, levelA, levelB, windDifficulty))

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

    newRuns = [{'seed': seed, 'rounds': rounds, 'matchupWinds': matchupWinds, 'finished': time.strftime('%Y-%m-%d %H:%M:%S'),
                'secondsTaken': round((time.time() - start) / len(seeds))} for seed in seeds]
    rows = oldRows + rows
    rows.sort(key=lambda r: (r['kind'], r.get('level', 0), r['windDifficulty'], r['seed'], r['round']))
    with open(args.csv, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print('Saved every round to %s (%.0f s in total, %d rounds in the file)' % (args.csv, time.time() - start, len(rows)))

    settings = dict(model)
    settings['runs'] = (oldSettings['runs'] if oldSettings else []) + newRuns
    settings['checks'] = {'targetThrows': TARGET_THROWS, 'targetShare': TARGET_SHARE, 'calmWind': CALM_WIND,
                          'hardWind': HARD_WIND, 'windSlowdown': WIND_SLOWDOWN}
    with open(settingsFile, 'w') as f:
        json.dump(settings, f, indent=2)
    print('Saved the settings of these results to %s' % settingsFile)

    soloRounds = len(set((r['seed'], r['round']) for r in rows if r['kind'] == 'solo'))
    summarise(rows, game, soloRounds)

if __name__ == '__main__':
    main()

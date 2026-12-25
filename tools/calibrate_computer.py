"""Works out the computer player's aimError values from the firstThrowHitRate values in COMPUTER_LEVELS.

Run it from the project folder:

    python3 tools/calibrate_computer.py

It plays many first throws of a round in secret (nothing is drawn or heard): random skylines, no wind, Earth gravity,
and the computer on a random side. firstThrowHitRate is the hit rate with no wind; windAimPenalty decides how much
a wind lowers it. For each level it finds the aimError that
makes the computer hit with about the wanted share of its first throws, then prints lines to copy into the
COMPUTER_LEVELS table in src/gorillapy/__init__.py.

Only the first throw is tested here. To see how the levels do over whole rounds (homing in, wind changes, craters),
run tools/simulate_games.py.

More rounds give steadier numbers but take longer: about 0.04 seconds per round.
"""

import argparse, os, random, sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy') # no window
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy') # no sound
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import gorillapy as g
from progress import Progress # tools/progress.py

GRAVITY = 9.8
MAX_AIM_ERROR = 60.0
SEARCH_STEPS = 20 # halvings of the search range per level: enough to pin aimError to 0.1


def makeRounds(count, samples):
    """Makes the test rounds. For each one it stores the computer's best throw and, for every sample, the two random
    numbers its error will use. Using the same random numbers for every aimError tried keeps the comparison fair."""
    rounds = []
    progress = Progress(count, 'Test rounds made')
    progress.update(0, force=True)
    for i in range(count):
        skylineSurf, (gor1, gor2) = g.makeRound() # the game's own skylines, so the same rules apply
        wind = 0 # firstThrowHitRate is measured with no wind
        side = random.choice([1, 2])
        best = g.chooseComputerShot(side, wind, GRAVITY, gor1, gor2, skylineSurf)
        chances = [(random.gauss(0, 1), random.gauss(0, 1)) for sample in range(samples)]
        rounds.append({'side': side, 'wind': wind, 'gor1': gor1, 'gor2': gor2, 'best': best, 'chances': chances,
                       'mask': g.makeSkyMask(skylineSurf), 'target': 'gorilla2' if side == 1 else 'gorilla1', 'results': {}})
        progress.update(i + 1)
    progress.finish()
    return rounds

def hits(r, throw):
    """True if this throw hits the other gorilla in test round r. Results are remembered, since many tries end up
    with the same whole-number angle and velocity."""
    if throw not in r['results']:
        hit = g.simulateThrow(throw[0], throw[1], r['side'], r['wind'], GRAVITY, r['gor1'], r['gor2'], r['mask'])[0]
        r['results'][throw] = hit == r['target']
    return r['results'][throw]

def firstThrowHitRate(rounds, aimError):
    tries = hitCount = 0
    for r in rounds:
        for chances in r['chances']:
            throw = g.addAimError(r['best'][0], r['best'][1], max(aimError, g.COMPUTER_MIN_AIM_ERROR), *chances)
            hitCount += hits(r, throw)
            tries += 1
    return hitCount / float(tries)

def main():
    parser = argparse.ArgumentParser(description='Work out aimError values for the computer player.')
    parser.add_argument('--rounds', type=int, default=200, help='how many test rounds to play (default 200)')
    parser.add_argument('--samples', type=int, default=20, help='tries per round for each aimError (default 20)')
    parser.add_argument('--seed', type=int, default=1, help='random seed, so a run can be repeated (default 1)')
    args = parser.parse_args()
    random.seed(args.seed)

    print('Making %d test rounds...' % args.rounds)
    rounds = makeRounds(args.rounds, args.samples)
    ceiling = firstThrowHitRate(rounds, 0)
    print('With the smallest error allowed (%.1f), the computer hits with %.0f%% of first throws.\n' % (
        g.COMPUTER_MIN_AIM_ERROR, ceiling * 100))

    lines = []
    results = []
    levels = sorted(g.COMPUTER_LEVELS)
    progress = Progress(len(levels) * SEARCH_STEPS, 'Search steps for aimError')
    progress.update(0, force=True)
    for levelIndex, level in enumerate(levels):
        settings = g.COMPUTER_LEVELS[level]
        target = settings['firstThrowHitRate']
        if firstThrowHitRate(rounds, g.COMPUTER_MIN_AIM_ERROR) < target:
            aimError = g.COMPUTER_MIN_AIM_ERROR
            results.append('%s: even the smallest error hits less than %.0f%% of the time; using %.1f.' % (
                settings['name'], target * 100, aimError))
        else:
            low, high = g.COMPUTER_MIN_AIM_ERROR, MAX_AIM_ERROR # the hit rate goes down as the error goes up
            for step in range(SEARCH_STEPS):
                middle = (low + high) / 2.0
                if firstThrowHitRate(rounds, middle) >= target:
                    low = middle
                else:
                    high = middle
                progress.update(levelIndex * SEARCH_STEPS + step + 1)
            aimError = round(low, 1)
        progress.update((levelIndex + 1) * SEARCH_STEPS)
        results.append('%-7s aimError %4.1f -> hits with %.0f%% of first throws (wanted %.0f%%)' % (
            settings['name'], aimError, firstThrowHitRate(rounds, aimError) * 100, target * 100))
        lines.append("    %d: {'name': %-9s 'firstThrowHitRate': %.2f, 'aimError': %-5s 'windAimPenalty': %g, 'errorShrink': %g, 'windSetback': %g}," % (
            level, repr(settings['name']) + ',', target, '%.1f,' % aimError, settings['windAimPenalty'],
            settings['errorShrink'], settings['windSetback']))

    progress.finish()
    print()
    print('\n'.join(results))
    print('\nCopy these lines into COMPUTER_LEVELS in src/gorillapy/__init__.py:\n')
    print('\n'.join(lines))

if __name__ == '__main__':
    main()

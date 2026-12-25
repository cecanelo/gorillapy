"""Builds notebooks/difficulty_analysis.ipynb (the cells below), to be executed with jupyter nbconvert."""
import nbformat as nbf

cells = []
def md(text):
    cells.append(nbf.v4.new_markdown_cell(text.strip('\n')))
def code(text):
    cells.append(nbf.v4.new_code_cell(text.strip('\n')))

md(r'''
# How the computer levels and wind levels play

This notebook analyses the computer-against-computer simulation in `simulation_results.csv`, made with

```
python3 tools/simulate_games.py --rounds 1000 --matchup-winds all --csv notebooks/simulation_results.csv
```

It answers two questions:

1. **How do the three computer levels (Easy, Medium, Hard) and the four wind levels (No wind, Steady, Gusty, Stormy) differ?**
2. **Do they interact?** That is, does wind make some computer levels struggle more than others?

**The data.** There are two kinds of rounds:

- **Solo rounds:** one computer throws at a gorilla that never throws back, until it hits. These measure *how many throws each level needs to hit*, for every combination of computer level and wind level (12 combinations, 1,000 rounds each).
- **Matchups:** two computers play each other. These measure *win rates*, for each pair of levels in each wind level.

**A paired design.** Every combination replays the same 1,000 skylines and starting winds (round 0 is the same city for every combination), and the computer's own random luck is the same for a given round and level. So comparisons are made **round by round**, which removes most of the luck of the skylines and makes them much more precise than comparing separate samples. The uncertainty ranges below come from a *paired bootstrap*: the rounds are resampled as a whole, keeping each round's results together.
''')

code(r'''
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

rows = pd.read_csv('simulation_results.csv')
settings = json.load(open('simulation_results_settings.json'))

LEVELS = {int(k): v['name'] for k, v in settings['computerLevels'].items()}
WINDS = {int(k): v['name'] for k, v in settings['windLevels'].items()}
MAX_THROWS = settings['run']['maxSoloThrows']
ROUNDS = settings['run']['rounds']

# Chart style: thin marks, quiet grid and axes, text in grey inks (never in the series colour).
LEVEL_COLORS = {1: '#257de0', 2: '#f47230', 3: '#00b894'} # Easy blue, Medium orange, Hard aqua
TEXT, TEXT_2, GRID = '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({
    'figure.dpi': 110, 'font.size': 10, 'axes.edgecolor': '#bbbbbb', 'axes.labelcolor': TEXT_2,
    'xtick.color': TEXT_2, 'ytick.color': TEXT_2, 'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8,
    'axes.spines.top': False, 'axes.spines.right': False, 'axes.titlecolor': TEXT, 'axes.titlesize': 11,
    'legend.frameon': False, 'lines.linewidth': 2,
})
pd.set_option('display.precision', 2)
print('Run finished %s, %d rounds per combination, seed %d' % (settings['finished'], ROUNDS, settings['run']['seed']))
''')

md(r'''
## 1. The settings that produced the data

The computer levels and wind levels as they were when the simulation ran. If the game's settings change, these results no longer describe it, and the simulation needs to be run again.
''')

code(r'''
computer = pd.DataFrame(settings['computerLevels']).T.set_index('name')
computer = computer[['firstThrowHitRate', 'aimError', 'errorShrink', 'windSetback']]
wind = pd.DataFrame(settings['windLevels']).T.set_index('name')[['startWind', 'windChange', 'windLimit']]
display(computer, wind)
print('Line of sight blocked:', settings['blockLineOfSight'], '| gravity:', settings['run']['gravity'],
      '| aim error never below', settings['computer']['minAimError'],
      '| homing-in pace varies by +/-', settings['computer']['shrinkVariation'])
''')

md(r'''
## 2. Outcomes of the solo rounds

A solo round normally ends with a **hit**. Two other endings are possible:

- **No hit:** the round was stopped at 100 throws. This happens when the wind never changes (Steady) and a strong wind makes the other gorilla unreachable with the throws the computer tries.
- **Hit itself:** a throw went almost straight up and fell back on the computer's own gorilla. In a real game that gives the opponent a point.

Both are rare. In the analysis they are treated as **unfinished rounds**: we know the computer hadn't hit by that throw, but not when it would have. Survival analysis (the Kaplan-Meier method) handles such rounds correctly, instead of counting them as, say, 101 throws.
''')

code(r'''
solo = rows[rows.kind == 'solo'].copy()
solo['level'] = solo.level.astype(int)
solo['Level'] = solo.level.map(LEVELS)
solo['Wind'] = solo.windDifficulty.map(WINDS)
solo['hit'] = solo.outcome == 'hit'

outcomes = solo.pivot_table(index=['Level', 'Wind'], columns='outcome', values='round', aggfunc='count', fill_value=0, sort=False)
display(outcomes)
''')

md(r'''
## 3. Summary of throws to hit

For every combination:

- **First throw:** the share of rounds where the first throw hit, with a 95% range.
- **Mean throws:** the average number of throws to hit (strictly, the *restricted mean*: the average of the throws needed, counting at most 100), with a 95% range from the paired bootstrap.
- **Median** and **90% by:** half of the rounds hit by the median throw, and 90% hit by the "90% by" throw.

The helper functions below compute these from the Kaplan-Meier curve.
''')

code(r'''
def km_curve(throws, hit, weights=None, horizon=MAX_THROWS):
    """Kaplan-Meier curve for whole-numbered throws: survival[t] is the share of rounds without a hit after t throws
    (survival[0] = 1). Rounds that ended without a hit count as unfinished at their last throw. weights repeats
    rounds, for the bootstrap."""
    weights = np.ones(len(throws)) if weights is None else weights
    events = np.bincount(throws[hit], weights=weights[hit], minlength=horizon + 2)[:horizon + 1]
    exits = np.bincount(throws, weights=weights, minlength=horizon + 2)[:horizon + 1]
    atRisk = weights.sum() - np.concatenate([[0], np.cumsum(exits)[:-1]]) # rounds still going at throw t
    with np.errstate(invalid='ignore', divide='ignore'):
        hazard = np.where(atRisk > 0, events / atRisk, 0)
    hazard[0] = 0
    return np.cumprod(1 - hazard)

def mean_throws(survival):
    """Restricted mean: the average of min(throws to hit, horizon) = sum of survival[0..horizon-1]."""
    return survival[:-1].sum()

def throw_reached(survival, share):
    """The first throw by which at least `share` of the rounds have hit."""
    return int(np.argmax(survival <= 1 - share + 1e-12))

def wilson(k, n, z=1.96):
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    spread = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return p, centre - spread, centre + spread

# One array per combination, indexed by round number, so the bootstrap can resample rounds together.
cells = {}
for (level, windLevel), group in solo.groupby(['level', 'windDifficulty']):
    group = group.sort_values('round')
    assert (group['round'].values == np.arange(ROUNDS)).all()
    cells[(level, windLevel)] = (group.throws.values.astype(int), group.hit.values)

# Paired bootstrap: the same resampled rounds for every combination.
rng = np.random.default_rng(1)
BOOT = 2000
bootWeights = np.array([np.bincount(rng.integers(0, ROUNDS, ROUNDS), minlength=ROUNDS) for b in range(BOOT)])
bootMeans = {key: np.array([mean_throws(km_curve(t, h, w)) for w in bootWeights]) for key, (t, h) in cells.items()}

summary = []
for (level, windLevel), (throws, hit) in cells.items():
    survival = km_curve(throws, hit)
    p, low, high = wilson(((throws == 1) & hit).sum(), len(throws))
    lowMean, highMean = np.percentile(bootMeans[(level, windLevel)], [2.5, 97.5])
    summary.append({'level': level, 'wind': windLevel, 'Level': LEVELS[level], 'Wind': WINDS[windLevel],
                    'First throw %': 100 * p, 'First throw range': '%.0f-%.0f%%' % (100 * low, 100 * high),
                    'Mean throws': mean_throws(survival), 'Mean range': '%.2f-%.2f' % (lowMean, highMean),
                    'Median': throw_reached(survival, 0.5), '90% by': throw_reached(survival, 0.9)})
summary = pd.DataFrame(summary)
display(summary.drop(columns=['level', 'wind']).set_index(['Level', 'Wind']))
''')

md(r'''
### The whole grid at a glance

Each square is one combination of computer level and wind level. Darker means more throws (left) or a lower first-throw hit rate (right), so darker is easier for you in both.
''')

code(r'''
def heatmap(ax, values, title, fmt, cmap, reverse=False):
    grid = values.reindex(index=[LEVELS[l] for l in LEVELS], columns=[WINDS[w] for w in WINDS])
    image = ax.imshow(grid.values, cmap=cmap if not reverse else cmap + '_r', aspect='auto')
    ax.set_xticks(range(len(grid.columns)), grid.columns)
    ax.set_yticks(range(len(grid.index)), grid.index)
    ax.grid(False)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    low, high = np.nanmin(grid.values), np.nanmax(grid.values)
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            value = grid.values[i, j]
            dark = (value - low) / (high - low) > 0.55
            if reverse:
                dark = (value - low) / (high - low) < 0.45
            ax.text(j, i, fmt % value, ha='center', va='center', fontsize=11, color='white' if dark else TEXT)
    ax.set_title(title, loc='left')

fig, axes = plt.subplots(1, 2, figsize=(11, 3.2))
heatmap(axes[0], summary.pivot(index='Level', columns='Wind', values='Mean throws'), 'Mean throws to hit', '%.1f', 'Blues')
heatmap(axes[1], summary.pivot(index='Level', columns='Wind', values='First throw %'), 'First throw hits (%)', '%.0f', 'Blues', reverse=True)
fig.tight_layout()
plt.show()
''')

md(r'''
## 4. Throws-to-hit curves

The main picture. Each panel is one wind level; each line is one computer level. A line shows the **share of rounds still without a hit** after each throw: it starts at 100% and drops as rounds end with a hit. A line that drops fast is a strong level; a long tail means some rounds drag on.
''')

code(r'''
SHOW_THROWS = 25
fig, axes = plt.subplots(1, 4, figsize=(13, 3.6), sharey=True)
for ax, windLevel in zip(axes, WINDS):
    for level in LEVELS:
        throws, hit = cells[(level, windLevel)]
        survival = km_curve(throws, hit)[:SHOW_THROWS + 1]
        ax.step(range(len(survival)), 100 * survival, where='post', color=LEVEL_COLORS[level], label=LEVELS[level])
    ax.set_title(WINDS[windLevel], loc='left')
    ax.set_xlabel('Throws')
    ax.set_xlim(0, SHOW_THROWS)
    ax.set_ylim(0, 102)
axes[0].set_ylabel('Rounds without a hit yet (%)')
axes[0].legend(loc='upper right')
fig.tight_layout()
plt.show()
''')

md(r'''
## 5. The interaction plot

Mean throws to hit against wind level, one line per computer level, with 95% ranges. The vertical axis is **logarithmic**, so equal distances mean equal *percentage* changes:

- **Parallel lines** would mean wind slows every level down by the same percentage (no interaction).
- **Lines that converge or spread** mean wind affects some levels more than others (an interaction).
''')

code(r'''
fig, ax = plt.subplots(figsize=(7.5, 4.2))
x = np.arange(len(WINDS))
for level in LEVELS:
    part = summary[summary.level == level].sort_values('wind')
    ranges = np.array([np.percentile(bootMeans[(level, w)], [2.5, 97.5]) for w in part.wind])
    means = part['Mean throws'].values
    ax.errorbar(x, means, yerr=[means - ranges[:, 0], ranges[:, 1] - means], color=LEVEL_COLORS[level],
                marker='o', markersize=7, capsize=3, label=LEVELS[level])
    ax.annotate(LEVELS[level], (x[-1], means[-1]), xytext=(10, 0), textcoords='offset points', va='center', color=TEXT)
ax.set_yscale('log')
ax.set_yticks([1.5, 2, 3, 4, 5, 6, 8, 10], ['1.5', '2', '3', '4', '5', '6', '8', '10'])
ax.minorticks_off()
ax.set_xticks(x, [WINDS[w] for w in WINDS])
ax.set_xlim(-0.3, len(WINDS) - 0.4)
ax.set_ylabel('Mean throws to hit (log scale)')
ax.set_title('Mean throws to hit, by wind level', loc='left')
ax.legend(loc='upper left')
fig.tight_layout()
plt.show()
''')

md(r'''
## 6. Wind's effect, round by round

For each computer level, the mean throws in each wind level **divided by** the mean throws with no wind, on the same rounds. A value of 1.40 means wind made that level need 40% more throws. The dashed line marks the design target: Stormy wind should need at least 25% more throws than no wind.

The wind effect can be split in two:

- **Steady vs No wind:** the effect of there being a wind at all (it never changes during a round).
- **Stormy vs Steady:** the extra effect of the wind *changing* between throws.
''')

code(r'''
def ratio(level, windA, windB):
    """Mean throws in windA divided by windB for one level, with a paired-bootstrap 95% range."""
    point = summary.set_index(['level', 'wind']).loc[(level, windA), 'Mean throws'] / \
            summary.set_index(['level', 'wind']).loc[(level, windB), 'Mean throws']
    boot = bootMeans[(level, windA)] / bootMeans[(level, windB)]
    return point, *np.percentile(boot, [2.5, 97.5])

comparisons = [(2, 1, 'Steady vs No wind'), (3, 1, 'Gusty vs No wind'), (4, 1, 'Stormy vs No wind'),
               (4, 2, 'Stormy vs Steady')]
effects = pd.DataFrame([{'Comparison': name, 'Level': LEVELS[level], 'level': level,
                         **dict(zip(['Ratio', 'Low', 'High'], ratio(level, a, b)))}
                        for a, b, name in comparisons for level in LEVELS])

fig, ax = plt.subplots(figsize=(8, 4.4))
positions = []
for i, (a, b, name) in enumerate(comparisons):
    for j, level in enumerate(LEVELS):
        row = effects[(effects.Comparison == name) & (effects.level == level)].iloc[0]
        y = i * 4 + j
        positions.append(y)
        ax.plot([row.Low, row.High], [y, y], color=LEVEL_COLORS[level], linewidth=2)
        ax.plot(row.Ratio, y, 'o', color=LEVEL_COLORS[level], markersize=8, markeredgecolor='white', markeredgewidth=1.5,
                label=LEVELS[level] if i == 0 else None)
        ax.annotate('%+.0f%%' % (100 * (row.Ratio - 1)), (row.High, y), xytext=(5, 0), textcoords='offset points',
                    va='center', fontsize=8.5, color=TEXT_2)
ax.axvline(1, color='#999999', linewidth=1)
ax.axvline(settings['checks']['windSlowdown'], color='#999999', linewidth=1, linestyle='--')
ax.set_yticks([i * 4 + 1 for i in range(len(comparisons))], [c[2] for c in comparisons])
ax.grid(axis='y', visible=False)
ax.text(settings['checks']['windSlowdown'], -0.9, ' 25% target', color=TEXT_2, fontsize=8.5, va='bottom')
ax.set_ylim(len(comparisons) * 4 - 1.2, -1.6)
ax.set_xlabel('Mean throws, ratio (1 = no change)')
ax.set_title("Wind's effect on throws to hit, same rounds compared", loc='left', pad=22)
ax.legend(loc='lower right', bbox_to_anchor=(1, 1.0), ncol=3, fontsize=9)
fig.tight_layout()
plt.show()
display(effects.drop(columns='level').set_index(['Comparison', 'Level']))
''')

md(r'''
### Is the interaction real?

If wind slowed every level by the same percentage, the ratio of the Stormy effect for one level to the Stormy effect for another would be 1. The table compares each level's Stormy-vs-No-wind ratio with Easy's, with paired-bootstrap ranges. A range that excludes 1 means wind affects the two levels differently.
''')

code(r'''
interaction = []
for level in [2, 3]:
    boot = (bootMeans[(level, 4)] / bootMeans[(level, 1)]) / (bootMeans[(1, 4)] / bootMeans[(1, 1)])
    point = ratio(level, 4, 1)[0] / ratio(1, 4, 1)[0]
    low, high = np.percentile(boot, [2.5, 97.5])
    interaction.append({'Compared with Easy': LEVELS[level], 'Ratio of Stormy effects': point,
                        '95% range': '%.2f-%.2f' % (low, high), 'Excludes 1': not (low <= 1 <= high)})
display(pd.DataFrame(interaction).set_index('Compared with Easy'))
''')

md(r'''
### Check: leaving out the stuck rounds

In Steady wind a few rounds never end (Easy 2, Medium 3, Hard 5), and each counts as 100 throws in the mean. Hard averages only 2 to 3 throws, so its 5 stuck rounds alone add about half a throw. That is why Hard seems slower in Steady (2.74) than in Gusty (2.57), even though Gusty is the harder wind.

Here those rounds are left out, for that level, **in every wind level**, so the comparison stays round-by-round. The medians don't change, because a handful of rounds can't move them.
''')

code(r'''
stuck = solo[solo.outcome == 'no hit'].groupby('level')['round'].apply(set)
rowsOut = []
for level in LEVELS:
    keep = np.ones(ROUNDS, bool)
    keep[list(stuck.get(level, set()))] = False
    weights = bootWeights * keep                 # dropped rounds get zero weight in every resample
    means, boots = {}, {}
    for windLevel in WINDS:
        throws, hit = cells[(level, windLevel)]
        means[windLevel] = mean_throws(km_curve(throws[keep], hit[keep]))
        boots[windLevel] = np.array([mean_throws(km_curve(throws, hit, w)) for w in weights])
    row = {'Level': LEVELS[level], 'Rounds left out': int((~keep).sum())}
    for windLevel in WINDS:
        row['Mean, ' + WINDS[windLevel]] = round(means[windLevel], 2)
    for a, b, name in comparisons:
        low, high = np.percentile(boots[a] / boots[b], [2.5, 97.5])
        row[name] = '%+.0f%% (%+.0f to %+.0f%%)' % (100 * (means[a] / means[b] - 1), 100 * (low - 1), 100 * (high - 1))
    rowsOut.append(row)
display(pd.DataFrame(rowsOut).set_index('Level').T)
''')

md(r'''
## 7. A model of the whole grid

A single regression puts numbers on the two main effects and their interaction. It models the number of throws to hit with a **log link**, so every effect is a *times as many throws* factor, matching the log scale of the interaction plot:

`throws ~ computer level × wind level`

It's a Poisson regression with **cluster-robust standard errors** (clustered by round, because every round appears in all 12 combinations). The robust errors make the result valid even though throws vary more than a Poisson count would. Rounds that ended without a hit (about 1%) are left out of this model; the survival analysis above includes them.

The test at the end asks whether the interaction terms, taken together, explain more than chance would.
''')

code(r'''
model_data = solo[solo.hit]

# Design matrix: an intercept, dummies for Medium and Hard, dummies for each wind level after No wind, and their products.
columns = {'Intercept': np.ones(len(model_data))}
for level in list(LEVELS)[1:]:
    columns['Level ' + LEVELS[level]] = (model_data.level == level).values * 1.0
for windLevel in list(WINDS)[1:]:
    columns['Wind ' + WINDS[windLevel]] = (model_data.windDifficulty == windLevel).values * 1.0
for level in list(LEVELS)[1:]:
    for windLevel in list(WINDS)[1:]:
        columns['Level %s:Wind %s' % (LEVELS[level], WINDS[windLevel])] = columns['Level ' + LEVELS[level]] * columns['Wind ' + WINDS[windLevel]]
X = np.column_stack(list(columns.values()))
y = model_data.throws.values.astype(float)
groups = model_data['round'].values

# Poisson regression with a log link, fitted by Newton's method.
beta = np.zeros(X.shape[1])
beta[0] = np.log(y.mean())
for step in range(50):
    mu = np.exp(X @ beta)
    change = np.linalg.solve(X.T @ (X * mu[:, None]), X.T @ (y - mu))
    beta += change
    if np.abs(change).max() < 1e-10:
        break
mu = np.exp(X @ beta)

# Cluster-robust ("sandwich") covariance, clustered by round, with the usual small-sample factor.
bread = np.linalg.inv(X.T @ (X * mu[:, None]))
scores = pd.DataFrame(X * (y - mu)[:, None]).groupby(groups).sum().values
G = scores.shape[0]
covariance = bread @ (scores.T @ scores) @ bread * G / (G - 1)
se = np.sqrt(np.diag(covariance))

z = beta / se
factors = pd.DataFrame({'Factor': np.exp(beta), 'Low': np.exp(beta - 1.96 * se), 'High': np.exp(beta + 1.96 * se),
                        'p': 2 * stats.norm.sf(np.abs(z))}, index=list(columns))
display(factors.style.format({'Factor': '{:.2f}', 'Low': '{:.2f}', 'High': '{:.2f}', 'p': '{:.3g}'}))

# Wald test: are all the interaction terms zero?
inter = [i for i, name in enumerate(columns) if ':' in name]
b = beta[inter]
wald = b @ np.linalg.solve(covariance[np.ix_(inter, inter)], b)
print('Interaction terms together: Wald chi-squared = %.1f on %d degrees of freedom, p = %.2g' % (
    wald, len(inter), stats.chi2.sf(wald, len(inter))))
''')

md(r'''
**How to read the factors.** *Intercept* is the mean throws for Easy with no wind. *Level Medium* and *Level Hard* are the factors for those levels with no wind (for example 0.6 = 40% fewer throws than Easy). *Wind Gusty* and the others are wind's factors for Easy. A term such as *Level Hard:Wind Stormy* says how much Stormy wind's factor differs for Hard compared with Easy: 1 means the same, below 1 means Stormy slows Hard down less than it slows Easy.
''')

md(r'''
## 8. Matchups

Two computers playing each other, in each wind level. Sides swap every round, and the left side always throws first.

**Left:** how often the weaker level wins. **Right:** for two computers of the same level, how often the one throwing first wins (50% would mean throwing first doesn't matter).
''')

code(r'''
match = rows[rows.kind == 'match'].copy()
match['leftLevel'] = match.leftLevel.astype(int)
match['rightLevel'] = match.rightLevel.astype(int)

def winner(row):
    if row.outcome == 'draw':
        return None
    return row.leftLevel if row.outcome == 'left wins' else row.rightLevel
match['winner'] = match.apply(winner, axis=1)

pairs = [(1, 2), (1, 3), (2, 3)]
results = []
for windLevel in WINDS:
    for a, b in pairs:
        part = match[(match.windDifficulty == windLevel) & (match[['leftLevel', 'rightLevel']].min(axis=1) == a)
                     & (match[['leftLevel', 'rightLevel']].max(axis=1) == b)]
        p, low, high = wilson((part.winner == a).sum(), len(part))
        results.append({'Wind': WINDS[windLevel], 'wind': windLevel, 'Matchup': '%s vs %s' % (LEVELS[a], LEVELS[b]),
                        'Weaker wins %': 100 * p, 'Low': 100 * low, 'High': 100 * high, 'Draws': part.winner.isna().sum()})
    for level in LEVELS:
        part = match[(match.windDifficulty == windLevel) & (match.leftLevel == level) & (match.rightLevel == level)]
        p, low, high = wilson((part.outcome == 'left wins').sum(), len(part))
        results.append({'Wind': WINDS[windLevel], 'wind': windLevel, 'Matchup': '%s vs %s' % (LEVELS[level], LEVELS[level]),
                        'First thrower wins %': 100 * p, 'Low': 100 * low, 'High': 100 * high,
                        'Draws': (part.outcome == 'draw').sum()})
results = pd.DataFrame(results)

fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
x = np.arange(len(WINDS))
mixed = results.dropna(subset=['Weaker wins %'])
pairColors = {'Easy vs Medium': LEVEL_COLORS[1], 'Easy vs Hard': LEVEL_COLORS[2], 'Medium vs Hard': LEVEL_COLORS[3]}
for k, (name, part) in enumerate(mixed.groupby('Matchup', sort=False)):
    offset = (k - 1) * 0.12
    axes[0].errorbar(x + offset, part['Weaker wins %'], yerr=[part['Weaker wins %'] - part.Low, part.High - part['Weaker wins %']],
                     fmt='o-', color=pairColors[name], markersize=6, capsize=2, label=name)
axes[0].set_title('Weaker level wins (%)', loc='left')
axes[0].set_ylim(0, 50)
same = results.dropna(subset=['First thrower wins %'])
for k, (name, part) in enumerate(same.groupby('Matchup', sort=False)):
    level = [l for l in LEVELS if name.startswith(LEVELS[l])][0]
    offset = (k - 1) * 0.12
    axes[1].errorbar(x + offset, part['First thrower wins %'], yerr=[part['First thrower wins %'] - part.Low, part.High - part['First thrower wins %']],
                     fmt='o-', color=LEVEL_COLORS[level], markersize=6, capsize=2, label=name)
axes[1].axhline(50, color='#999999', linewidth=1)
axes[1].set_title('Same level: first thrower wins (%)', loc='left')
axes[1].set_ylim(40, 75)
for ax in axes:
    ax.set_xticks(x, [WINDS[w] for w in WINDS])
    ax.legend(loc='upper left', ncol=3, fontsize=8.5)
fig.tight_layout()
plt.show()

table = results.assign(Share=results['Weaker wins %'].fillna(results['First thrower wins %']))
display(table.pivot(index='Matchup', columns='Wind', values='Share')[[WINDS[w] for w in WINDS]].round(0))
''')

md(r'''
## 9. The design checks

The two checks the simulation script prints, recomputed here:

- **Check 1:** with no wind, each level hits within its limit (Easy 15, Medium 8, Hard 4 throws) in at least 90% of rounds.
- **Check 2:** Stormy wind needs at least 25% more throws on average than no wind (the same rounds compared).
''')

code(r'''
checks = []
target = settings['checks']
for level in LEVELS:
    throws, hit = cells[(level, target['calmWind'])]
    limit = target['targetThrows'][str(level)]
    within = (hit & (throws <= limit)).sum()
    p, low, high = wilson(within, len(throws))
    verdict1 = 'PASS' if low >= target['targetShare'] else ('FAIL' if high < target['targetShare'] else 'UNCLEAR')
    r, rlow, rhigh = ratio(level, target['hardWind'], target['calmWind'])
    verdict2 = 'PASS' if rlow >= target['windSlowdown'] else ('FAIL' if rhigh < target['windSlowdown'] else 'UNCLEAR')
    checks.append({'Level': LEVELS[level], 'Check 1: within limit': '%.1f%% (%.1f-%.1f%%) within %d' % (100 * p, 100 * low, 100 * high, limit),
                   'Check 1': verdict1, 'Check 2: Stormy vs No wind': '%+.0f%% (%+.0f to %+.0f%%)' % (100 * (r - 1), 100 * (rlow - 1), 100 * (rhigh - 1)),
                   'Check 2': verdict2})
display(pd.DataFrame(checks).set_index('Level'))
''')

md(r'''
## 10. Key findings

Based on 1,000 rounds per combination, with the settings in section 1.

1. **The computer levels are clearly separated, in every wind.** With no wind, Easy needs about 5.7 throws to hit, Medium 3.6 and Hard 2.0. In the model, Medium needs about 0.63 times Easy's throws and Hard about 0.36 times. Medium sits roughly halfway between the two on a log scale, as intended. First throws hit about 10%, 22% and 40% of the time, matching the targets, and wind doesn't change them.

2. **Wind slows every level, and more changeable wind slows it more.** Compared with no wind, and leaving out the stuck rounds:
   - **Steady:** about +10% for every level. A wind that never changes costs only one extra correction.
   - **Gusty:** +24% to +33%.
   - **Stormy:** +38% to +58%.

   The order No wind < Steady < Gusty < Stormy holds for every level.

3. **There is a modest interaction: Hard copes with changing wind better than Easy and Medium.** Stormy wind adds +58% for Easy, +53% for Medium, but only +38% for Hard. Hard's Stormy effect is 0.88 times Easy's (range 0.82 to 0.95), and the model's test of all interaction terms is significant (p = 0.037). Easy and Medium react to wind about equally. So wind changes how *long* rounds take for everyone, but it barely changes the *order* or the gaps between levels, which is what the parallel-looking lines in section 5 show.

4. **The stuck rounds in Steady wind are a separate issue.** Ten rounds out of 3,000 in Steady wind never ended (Easy 2, Medium 3, Hard 5). They inflate Steady's means, especially Hard's, which made Steady look harder than Gusty for Hard. Left out, every level behaves consistently. In a real game such a round would last until the human hits.

5. **Matchups: wind narrows the gaps a little, and throwing first matters more at higher levels.** With no wind, Easy beats Medium in 32% of rounds and Hard in 15%, and Medium beats Hard in 28%. In Gusty and Stormy wind, the weaker level wins about 3 to 4 points more often. In same-level games, the side throwing first wins 54% (Easy), 58% (Medium) and 67% (Hard) of rounds with no wind: the better the thrower, the more an early hit decides the round.

6. **Both design checks pass.** Each level hits within its limit (15, 8 and 4 throws) in at least 90% of no-wind rounds (95.0%, 93.1% and 96.5%). Stormy wind adds at least 25% to every level's throws (+59%, +55% and +40%, with ranges entirely above 25%).

7. **One side effect worth knowing.** Easy sometimes hits itself with a throw that goes nearly straight up: 29 of 1,000 rounds with no wind, fewer in other winds. It's a free point for the human, which suits the easiest level.
''')

nb = nbf.v4.new_notebook()
nb['cells'] = cells
nb['metadata'] = {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
                  'language_info': {'name': 'python'}}
nbf.write(nb, '/home/carlos/Downloads/gorillapy-master/notebooks/difficulty_analysis.ipynb')
print('written')

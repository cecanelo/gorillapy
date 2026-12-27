"""tools/simulate_games.py checks where the results go before it plays anything."""

import os, tempfile, unittest
from helper import g, GameTest # helper also finds the tools folder
import simulate_games


class SavingTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def check(self, *path):
        csvFile = os.path.join(self.folder, *path)
        simulate_games.checkCanSave(csvFile, csvFile + '_settings.json')

    def test_makes_a_missing_folder_and_leaves_it_empty(self):
        self.check('new', 'results', 'games.csv')
        self.assertEqual(os.listdir(os.path.join(self.folder, 'new', 'results')), [])

    def test_leaves_existing_results_alone(self):
        path = os.path.join(self.folder, 'games.csv')
        with open(path, 'w') as f:
            f.write('results')
        self.check('games.csv')
        with open(path) as f:
            self.assertEqual(f.read(), 'results')

    def test_stops_when_the_results_cannot_be_saved(self):
        open(os.path.join(self.folder, 'file'), 'w').close()
        with self.assertRaises(SystemExit):
            self.check('file', 'games.csv') # a file is in the folder's place


class RoundTest(GameTest):
    def test_every_wind_level_gets_the_same_round(self):
        self.replace(simulate_games, 'g', g)
        for roundNumber in range(30):
            rounds = [simulate_games.setUpRound(1, roundNumber, wind) for wind in sorted(g.DIFFICULTIES)]
            self.assertEqual(len(set(side for skyline, gorPos, wind, side in rounds)), 1, 'round %d' % roundNumber)
            self.assertTrue(all(gorPos == rounds[0][1] for skyline, gorPos, wind, side in rounds))
            self.assertEqual(rounds[0][2], 0) # No wind


if __name__ == '__main__':
    unittest.main()

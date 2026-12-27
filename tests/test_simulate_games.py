"""tools/simulate_games.py checks where the results go before it plays anything."""

import os, tempfile, unittest
import helper # finds the tools folder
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


if __name__ == '__main__':
    unittest.main()

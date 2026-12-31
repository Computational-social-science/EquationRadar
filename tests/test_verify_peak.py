import unittest
from scripts.verify_peak import validate, verified


class ScoreRecord(unittest.TestCase):
    def test_corrupted_probability(self):
        data = verified()
        data["records"][0]["predictions"][0] += .01
        with self.assertRaises(ValueError):
            validate(data)

    def test_corrupted_score(self):
        data = verified()
        data["records"][1]["held_A"]["mse"] += .001
        with self.assertRaises(ValueError):
            validate(data)

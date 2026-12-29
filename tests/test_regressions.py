import unittest

from datawarden.drift import ks_statistic


class EmpiricalDistributionTests(unittest.TestCase):
    def test_ties_advance_both_samples(self):
        self.assertEqual(ks_statistic([1, 1, 2], [1, 1, 2]), 0)
        self.assertAlmostEqual(ks_statistic([1, 1, 2], [1, 2, 2]), 1 / 3)
        self.assertAlmostEqual(ks_statistic([1, 2, 2], [1, 1, 2]), 1 / 3)


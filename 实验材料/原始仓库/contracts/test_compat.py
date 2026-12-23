from unittest import TestCase
from redeem import amount_due

class LegacyAccounts(TestCase):
    def test_negative(self):
        self.assertEqual(amount_due(80, -10), 80)

    def test_zero(self):
        self.assertEqual(amount_due(80, 0), 80)

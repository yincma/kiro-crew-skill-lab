from unittest import TestCase
from redeem import amount_due

class Discounts(TestCase):
    def test_ordinary(self):
        self.assertEqual(amount_due(80, 25), 55)

    def test_excess(self):
        self.assertEqual(amount_due(80, 90), 0)

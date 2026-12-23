import unittest
from oms_stream import evaluate, parse


class Exposure(unittest.TestCase):
    def test_slots(self):
        a = [f"{i}=15" for i in range(96)]
        self.assertEqual(evaluate(a), "moyenne <= 15")
        self.assertEqual(evaluate(a[:-1]+[a[1]]), "incomplet")
        self.assertEqual(evaluate(a+["0=16"]), "conflit")
        self.assertEqual(evaluate(a[1:]+["0=15.1"]), "moyenne > 15")
        self.assertIsNone(parse("bad"))

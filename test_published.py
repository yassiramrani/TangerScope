import unittest
from published import events, report
from openaq_import import collect
from sensors import clean


class Sources(unittest.TestCase):
    def test_coverage(self):
        rows = list(events())
        air = [r for r in rows if r["domain"] == "air"]
        self.assertEqual(len(set(r["date"] for r in air)), 21)
        self.assertEqual(sum(r["complete"] for r in air), 17)
        self.assertIn("11.15 µg/m³", report(rows))
        self.assertEqual(sum(r["grain"] == "annual_range" for r in rows), 9)
        self.assertEqual(sum(r["grain"] == "interval" for r in rows), 1)
        self.assertTrue(all(clean(r) is None for r in rows))

    def test_station_filter(self):
        def mock(path, **params):
            if path == "locations":
                return [dict(id=1, name="test", coordinates={}, sensors=[
                    dict(id=i, parameter=dict(name=name)) for i, name in enumerate(["pm10","pm25"])])]
            self.assertEqual(path, "sensors/1/measurements")
            return [{"value": 10}]
        self.assertEqual(len(list(collect(mock))), 1)

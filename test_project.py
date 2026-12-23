import unittest
from demo import aggregate
from sensors import simulate, clean, alert, TZ
from datetime import datetime


class Project(unittest.TestCase):
    def setUp(self):
        self.rows = list(simulate(datetime(2026, 11, 1, tzinfo=TZ), 96))

    def test_joint_threshold(self):
        for pm, db, result in [(75,71,False),(76,70,False),(76,71,True),(74,69,False)]:
            self.assertEqual(alert(dict(pm25=pm, noise=db)), result)

    def test_invalid(self):
        for patch in [dict(ph=15), dict(noise=-1), dict(pm25=float("nan")),
                      dict(ts="bad"), dict(units={}), dict(station="unknown")]:
            self.assertIsNone(clean({**self.rows[0], **patch}))

    def test_day(self):
        self.assertTrue(all(clean(row) for row in self.rows))
        self.assertEqual(len(self.rows), 384)
        self.assertEqual([r["district"] for r in self.rows if alert(r)], ["Mghogha"])

    def test_aggregates(self):
        hours = list(aggregate(self.rows, 13))
        self.assertEqual(len(hours), 96)
        self.assertTrue(all(r["n"] == 4 and 0 <= r["score"] <= 100 for r in hours))
        self.assertEqual(len(list(aggregate(self.rows, 10))), 4)


class StreamingClassifier(unittest.TestCase):
    def test_replay_without_spark_context(self):
        import json
        from collections import Counter
        from stream import classify

        rows = simulate(datetime(2026, 11, 1, 8, tzinfo=TZ), 96)
        counts = Counter(classify(json.dumps(row)) for row in rows)
        self.assertEqual(counts, {"normal": 383, "alert": 1})
        for raw in [None, "{", "{}", "null"]:
            self.assertEqual(classify(raw), "invalid")

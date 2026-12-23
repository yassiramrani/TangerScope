import sqlite3
import unittest
from pathlib import Path
from datetime import datetime
from sensors import simulate, TZ, alert


class Monthly(unittest.TestCase):
    def test_weighting(self):
        db = sqlite3.connect(":memory:")
        db.create_function("least", 2, min)
        db.create_function("greatest", 2, max)
        db.execute("attach ':memory:' as tangerscope")
        db.execute("create table tangerscope.hourly(district, period, samples, alerts, pm25_avg, noise_avg, ph_avg)")
        db.executemany("insert into tangerscope.hourly values(?,?,?,?,?,?,?)",
                       [('X','2026-11-01T08',1,0,10.,40.,7.),('X','2026-11-01T09',3,1,30.,80.,7.)])
        query = Path(__file__).with_name("monthly.sql").read_text()
        self.assertEqual(db.execute(query).fetchone()[2:], (2,4,1,25.,70.,7.,63.9))
        db.close()

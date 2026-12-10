import unittest
from src.database import connect, initialize
from src.memory import new_state
from src.orchestrator import respond
class Smoke(unittest.TestCase):
    def test_schema(self):
        with connect(':memory:') as db:
            initialize(db)
            self.assertEqual(db.execute('select count(*) from seed_lots').fetchone()[0],0)
    def test_placeholder(self):
        with connect(':memory:') as db:
            initialize(db)
            self.assertIn('FAILED: Lot SL001 was not found.', respond('show SL001', new_state(), db))

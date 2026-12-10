import unittest
from src.database import connect, initialize
from src.contracts import State
from src.orchestrator import respond

class SafetyTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(':memory:')
        initialize(self.db)
        self.state = State()
        self.say('Register lot LOT-001, species Wheat, accession ACC-001, quantity 500 seeds')
    def tearDown(self): self.db.close()
    def say(self, text): return respond(text, self.state, self.db)
    def count(self): return self.db.execute('SELECT COUNT(*) FROM viability_trials').fetchone()[0]
    def test_eligibility(self):
        self.assertIn('No trial created', self.say('Is LOT-001 eligible for a trial with 50 seeds?'))
        self.assertEqual(self.count(), 0)
    def test_trial(self):
        self.assertIn('SUCCESS', self.say('Start trial for LOT-001 with 50 seeds'))
        self.assertEqual(self.count(), 1)
    def test_status_question(self):
        self.assertIn('ACTIVE', self.say('Is LOT-001 compromised?'))
    def test_status_write(self):
        self.assertIn('marked COMPROMISED', self.say('Mark LOT-001 as compromised'))
    def test_weight(self):
        self.assertIn('FAILED', self.say('Register lot LOT-002 species Rice, accession ACC-002, quantity 50 grams'))
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM seed_lots').fetchone()[0], 1)
    def test_cancel(self):
        self.say('Start trial for LOT-001')
        self.say('cancel')
        self.assertIsNone(self.state.pending)
        self.say('50')
        self.assertEqual(self.count(), 0)
    def test_new_request(self):
        self.say('Register lot LOT-002, accession ACC-002, quantity 200')
        self.say('Register lot LOT-003')
        self.assertEqual(self.state.pending.slots, {'lot_id':'LOT-003'})
    def test_greeting(self):
        self.say('Register lot LOT-002, accession ACC-002, quantity 200')
        self.say('Hello')
        self.assertIsNotNone(self.state.pending)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM seed_lots').fetchone()[0], 1)
    def test_help_and_list(self):
        self.assertIn('Commands:', self.say('help'))
        self.say('Start trial for LOT-001 with 50 seeds')
        self.assertIn('Trial 1:', self.say('list trials'))
    def test_negation(self):
        self.say('Please do not start trial for LOT-001 with 50 seeds')
        self.assertEqual(self.count(), 0)
    def test_weight_followup(self):
        self.say('Start trial for LOT-001')
        self.assertIn('FAILED', self.say('50 grams'))
        self.assertEqual(self.count(), 0)

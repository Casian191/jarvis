import unittest
from speech_turns import SpeechTurns


class SpeechTurnTests(unittest.TestCase):
    def test_accumulation(self):
        turns=SpeechTurns()
        self.assertIsNone(turns.collect('phone','Hallo JARVIS'))
        self.assertEqual(turns.collect('phone','fertig'),'Hallo JARVIS')
        self.assertNotIn('phone',turns.pending)

    def test_finish_word_only_at_end(self):
        turns=SpeechTurns()
        self.assertIsNone(turns.collect('phone','Wenn das Projekt fertig ist'))
        self.assertEqual(turns.collect('phone','erkläre es mir, fertig!'),'Wenn das Projekt fertig ist erkläre es mir')

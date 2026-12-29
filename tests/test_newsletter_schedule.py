import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from services.newsletter_schedule import ISTANBUL, mark_newsletter_sent, newsletter_due


def at(day, hour):
    return datetime(2026, 12, day, hour, 0, tzinfo=ISTANBUL)


class NewsletterScheduleTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.marker = Path(folder.name) / "data" / "sent.txt"

    def test_one_newsletter_per_day_at_eight(self):
        sent = []
        for day in (29, 30):
            for hour in (0, 7, 8, 12, 17):
                if newsletter_due(self.marker, at(day, hour)):
                    mark_newsletter_sent(self.marker, at(day, hour))
                    sent.append((day, hour))
        self.assertEqual(sent, [(29, 8), (30, 8)])

    def test_missed_morning_is_sent_by_next_run(self):
        self.assertTrue(newsletter_due(self.marker, at(29, 12)))

    def test_force_resends(self):
        mark_newsletter_sent(self.marker, at(29, 8))
        self.assertFalse(newsletter_due(self.marker, at(29, 9)))
        self.assertTrue(newsletter_due(self.marker, at(29, 9), force=True))


if __name__ == "__main__":
    unittest.main()

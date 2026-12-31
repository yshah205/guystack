import unittest
from datetime import datetime, timedelta, timezone

from quota import Reading, assess


class QuotaTests(unittest.TestCase):
    now = datetime(2026, 12, 30, tzinfo=timezone.utc)
    minute = timedelta(minutes=1)

    def reading(self, percent, age=0, reset=1):
        return Reading(percent, self.now - age * self.minute,
                       self.now + reset * self.minute)

    def evaluate(self, readings, verified=True):
        return assess(("session", "weekly", "model"), readings,
                      subscription_verified=verified, now=self.now,
                      max_age=5 * self.minute)

    def test_independent_thresholds(self):
        readings = dict(session=self.reading(79.9), weekly=self.reading(80),
                        model=self.reading(95))
        decision = self.evaluate(readings)
        self.assertEqual(decision.warnings, ("weekly",))
        self.assertEqual(decision.stopped, ("model",))
        self.assertFalse(decision.eligible)
        readings["model"] = self.reading(94.9)
        self.assertTrue(self.evaluate(readings).eligible)

    def test_expired_stale_and_missing_readings_require_refresh(self):
        decision = self.evaluate(dict(session=self.reading(99, age=1, reset=0),
                                      weekly=self.reading(10, age=6)))
        self.assertEqual(decision.unverified, ("session", "weekly", "model"))
        self.assertFalse(decision.eligible)

    def test_fresh_reading_after_reset_restores_eligibility(self):
        readings = {key: self.reading(10) for key in ("session", "weekly", "model")}
        self.assertTrue(self.evaluate(readings).eligible)
        self.assertFalse(self.evaluate(readings, verified=False).eligible)

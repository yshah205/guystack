from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
from zoneinfo import ZoneInfo

import usage

NY = ZoneInfo("America/New_York")
NOW = datetime(2026, 12, 30, 1, 30, tzinfo=NY).astimezone(timezone.utc)
# Shape of a real capture: the TUI drops spaces unevenly.
SCREEN = """
Currentsession·2x
█████████████████▌▌┃35%used
Resets3:50am(America/New_York)·2h20mof5h
Current week(allmodels)·Up t 2x
██████┃     12%used
Resets Jan 3, 2027at11pm(America/New_York)· day 3f7
"""


class ClaudeScreenTests(unittest.TestCase):
    def test_parses_session_and_week_with_reset_times(self):
        readings = usage.parse_claude_screen(SCREEN, NOW)
        self.assertEqual(set(readings), {"session", "week:allmodels"})
        self.assertEqual(readings["session"].used_percent, 35)
        self.assertEqual(readings["session"].resets_at,
                         datetime(2026, 12, 30, 3, 50, tzinfo=NY))
        self.assertEqual(readings["week:allmodels"].used_percent, 12)
        self.assertEqual(readings["week:allmodels"].resets_at,
                         datetime(2027, 1, 3, 23, 0, tzinfo=NY))

    def test_session_reset_earlier_in_the_day_rolls_to_tomorrow(self):
        screen = SCREEN.replace("3:50am", "1:15am")
        reset = usage.parse_claude_screen(screen, NOW)["session"].resets_at
        self.assertEqual(reset, datetime(2026, 12, 31, 1, 15, tzinfo=NY))

    def test_missing_session_value_does_not_borrow_the_week_value(self):
        # A later section with a clock-style reset could otherwise supply both
        # the percentage and the reset time for the session.
        screen = SCREEN.replace("35%used", "") + "Currentweek(other)40%usedResets9am(UTC)"
        self.assertNotIn("session", usage.parse_claude_screen(screen, NOW))

    def test_model_specific_week_becomes_its_own_window(self):
        screen = SCREEN + "Currentweek(Sonnetonly)██┃ 40%used\nResetsJan4at9am(America/New_York)"
        readings = usage.parse_claude_screen(screen, NOW)
        self.assertEqual(readings["week:sonnetonly"].used_percent, 40)
        self.assertEqual(readings["week:sonnetonly"].resets_at,
                         datetime(2027, 1, 4, 9, 0, tzinfo=NY))

    def test_cursor_moves_become_spaces_and_other_escapes_vanish(self):
        raw = b"\x1b[2mCurrent\x1b[1Csession\x1b[0m\x1b]0;title\x07 35%used"
        self.assertEqual(usage.strip_terminal(raw), "Current session 35%used")


def rate_event(stamp, primary, limit_id="codex"):
    window = lambda used, minutes, reset: {
        "used_percent": used, "window_minutes": minutes, "resets_at": reset}
    return json.dumps({"timestamp": stamp, "payload": {"rate_limits": {
        "limit_id": limit_id,
        "primary": window(primary, 300, 1798612966) if primary is not None else None,
        "secondary": window(15.0, 10080, 1799199766) if primary is not None else None,
        "plan_type": "plus", "credits": {"has_credits": False},
    }}})


class CodexLogTests(unittest.TestCase):
    def test_uses_newest_populated_codex_event(self):
        with tempfile.TemporaryDirectory() as directory:
            day = Path(directory) / "2026/12/30"
            day.mkdir(parents=True)
            (day / "rollout.jsonl").write_text("\n".join([
                rate_event("2026-12-30T05:00:00Z", 40.0),
                rate_event("2026-12-30T06:03:26Z", 95.0),
                rate_event("2026-12-30T06:04:00Z", None),
                rate_event("2026-12-30T06:05:00Z", 1.0, limit_id="premium"),
                "not json \"rate_limits\"",
            ]) + "\n")
            readings, plan, credits = usage.read_codex(Path(directory))
        self.assertEqual(plan, "plus")
        self.assertEqual(credits, {"has_credits": False})
        self.assertEqual(readings["5h"].used_percent, 95.0)
        self.assertEqual(readings["week"].used_percent, 15.0)
        self.assertEqual(readings["5h"].observed_at,
                         datetime(2026, 12, 30, 6, 3, 26, tzinfo=timezone.utc))

    def test_no_logs_means_no_readings(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(usage.read_codex(Path(directory)), ({}, None, {}))


class CheckTests(unittest.TestCase):
    def claude(self, screen=SCREEN, route=(True, "pro plan via claude.ai"), environ=None):
        with mock.patch.object(usage, "claude_route", return_value=route), \
             mock.patch.object(usage, "capture_claude_screen", return_value=screen), \
             mock.patch.dict(usage.os.environ, environ or {}, clear=False):
            return usage.check("claude", NOW, timedelta(minutes=15))

    def test_fresh_readings_below_thresholds_are_eligible(self):
        report = self.claude()
        self.assertTrue(report["decision"].eligible)
        self.assertEqual(usage.status_word(report["decision"]), "OK")

    def test_thresholds_warn_at_80_and_stop_at_95(self):
        self.assertEqual(usage.status_word(
            self.claude(SCREEN.replace("35%", "80%"))["decision"]), "WARN")
        self.assertEqual(usage.status_word(
            self.claude(SCREEN.replace("12%", "95%"))["decision"]), "STOP")

    def test_unparseable_screen_blocks(self):
        report = self.claude("Something changed")
        self.assertEqual(set(report["decision"].unverified), set(usage.CLAUDE_REQUIRED))
        self.assertEqual(usage.status_word(report["decision"]), "BLOCKED")

    def test_api_key_override_or_unverified_route_blocks(self):
        with mock.patch.dict(usage.os.environ, {"ANTHROPIC_API_KEY": "x"}):
            report = self.claude()
        self.assertFalse(report["decision"].eligible)
        self.assertIn("ANTHROPIC_API_KEY", report["notes"][-1])
        self.assertFalse(self.claude(route=(False, "console"))["decision"].eligible)

    def test_stale_codex_reading_blocks(self):
        observed = NOW - timedelta(minutes=40)
        readings = {name: usage.Reading(10.0, observed, NOW + timedelta(hours=3))
                    for name in usage.CODEX_REQUIRED}
        with mock.patch.object(usage, "read_codex", return_value=(readings, "plus", {})), \
             mock.patch.object(usage, "codex_route", return_value=(True, "plus")):
            report = usage.check("codex", NOW, timedelta(minutes=15))
        self.assertEqual(set(report["decision"].unverified), set(usage.CODEX_REQUIRED))
        self.assertIn("40 min old", report["notes"][0])

    def test_gemini_is_always_blocked(self):
        report = usage.check("gemini", NOW, timedelta(minutes=15))
        self.assertFalse(report["decision"].eligible)


if __name__ == "__main__":
    unittest.main()

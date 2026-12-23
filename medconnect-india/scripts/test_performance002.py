"""TEST ONLY. Exercise resource stops and evidence boundaries without starting a service."""

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch

from performance002_report import validate
from performance002_staging import check_config

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend/tests"))
from performance002 import Probe, staging_reserve  # noqa: E402
from performance001 import guard, stats  # noqa: E402


class Budgets(TestCase):
    def setUp(self):
        cm = patch.dict(os.environ, P2_LIMIT="25", P2_MINUTES="30", P2_STAGING="")
        cm.start()
        self.addCleanup(cm.stop)

    def test_staging_is_opt_in_and_cannot_skip_lower_steps(self):
        self.assertFalse(staging_reserve())
        os.environ["P2_LIMIT"] = "1000"
        with self.assertRaises(ValueError):
            Probe("paced")
        with patch("performance002.staging_reserve", return_value=True):
            self.assertEqual(Probe("paced").stages, [1, 5, 10, 15, 20, 25, 50, 100, 250, 500, 1000])

    def test_large_host_required_even_when_opted_in(self):
        os.environ["P2_STAGING"] = "ISOLATED_TEST_ONLY"
        with patch(
            "performance002.psutil.virtual_memory",
            return_value=SimpleNamespace(total=8 * 2**30, available=7 * 2**30),
        ):
            self.assertFalse(staging_reserve())

    def test_no_shortcut_for_duration(self):
        os.environ["P2_MINUTES"] = "15"
        with self.assertRaises(ValueError):
            Probe("endurance")
        for value in (30, 60, 240, 480):
            os.environ["P2_MINUTES"] = str(value)
            self.assertEqual(Probe("endurance").minutes, value)

    def exercise(self, **updates):
        probe = Probe("paced")
        probe.expected = 1
        row = dict(
            requestMs=stats([10]),
            endpoints={"read": stats([10])},
            completed=1,
            waitingLocks=0,
            endCheckedOut=0,
            unexpected=0,
            sqlMs=stats([9]),
            stop=[],
        )
        row.update(updates)
        probe.finish(row)
        return row["stop"]

    def test_independent_budgets(self):
        self.assertFalse(self.exercise())
        for field, value in (
            ("requestMs", stats([])),
            ("requestMs", stats([300])),
            ("endpoints", {"read": stats([302])}),
            ("completed", 0),
            ("waitingLocks", 1),
            ("endCheckedOut", 1),
            ("unexpected", 1),
            ("sqlMs", stats([101])),
        ):
            with self.subTest(field=field):
                self.assertTrue(self.exercise(**{field: value}))

    def test_pacing_and_loop_delays(self):
        p = Probe("endurance")
        p.delays.append(5001)
        p.pacing.append(6000)
        row = dict(
            requestMs=stats([1]),
            endpoints={},
            completed=0,
            waitingLocks=0,
            endCheckedOut=0,
            unexpected=0,
            sqlMs=stats([]),
            stop=[],
        )
        p.finish(row)
        self.assertIn("pacing gap >5s", row["stop"])
        self.assertIn("event loop gap >5s", row["stop"])

    def test_reject_wrong_database_before_connect(self):
        with patch.dict(
            os.environ,
            ENVIRONMENT="testing",
            SMS_PROVIDER="mock",
            DATABASE_URL="postgresql://127.0.0.1:5432/wrong",
            AUTH004_ADMIN_URL="postgresql://127.0.0.1:5432/wrong",
        ):
            with patch("performance001.psycopg.connect") as connect:
                with self.assertRaises(RuntimeError):
                    guard()
                connect.assert_not_called()

    def test_no_raw_evidence(self):
        for sample in (
            "bearer TEST-ONLY",
            "private@example.invalid",
            "https://localhost/",
            "postgresql://local",
            float("nan"),
        ):
            with self.assertRaises(ValueError):
                validate({"sample": sample})
        self.assertIn("123", validate({"count": 123}))

    def test_compose_local(self):
        check_config()


if __name__ == "__main__":
    main()

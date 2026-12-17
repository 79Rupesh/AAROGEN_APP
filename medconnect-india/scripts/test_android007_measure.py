"""TEST ONLY. Keep ANR counts isolated to the selected package and run."""
import unittest

from android007_measure import stability_events, launch_record


class EventTests(unittest.TestCase):
    def test_missing_total_is_not_wait_time(self):
        item = launch_record("Status: ok\nLaunchState: COLD\nWaitTime: 5620", "COLD")
        self.assertIsNone(item["total_ms"])
        self.assertTrue(item["missing"])
        self.assertEqual(item["wait_ms"],5620)

    def test_activity_transitions(self):
        for state in ["COLD","WARM","HOT"]:
            output=f"Status: ok\nLaunchState: {state}\nTotalTime: 45\nWaitTime: 50"
            self.assertEqual(launch_record(output,state)["total_ms"],45)
            with self.assertRaises(RuntimeError):
                launch_record(output,state,False)
            with self.assertRaises(RuntimeError):
                launch_record(output,"OTHER")

    def test_am_timeout_explicit(self):
        result=launch_record("Status: timeout\nLaunchState: UNKNOWN\nWaitTime: 10005", "COLD")
        self.assertEqual(result["am_status"],"timeout")
        self.assertIsNone(result["total_ms"])
        self.assertEqual(result["state"],"UNKNOWN")

    def test_epoch_events(self):
        log = """
            100.300  123 456 I am_anr  : [0,123,com.aarogen.health,0,Input dispatch timed out]
            101.200  123 456 I am_crash: [0,123,com.aarogen.health:worker,0,TEST ONLY]
            102.100  123 456 I am_anr  : [0,123,com.aarogen.health.extra,0,TEST ONLY]
            103.000  123 456 I am_anr  : [0,123,unrelated.app,0,com.aarogen.health]
            104.200  123 456 I am_kill : [0,123,com.aarogen.health,0,TEST ONLY]
        """
        self.assertEqual(stability_events(log, 100), {"am_anr": 1, "am_crash": 1})
        self.assertEqual(stability_events(log, 101), {"am_anr": 0, "am_crash": 1})
        self.assertEqual(stability_events(log, 102), {"am_anr": 0, "am_crash": 0})


if __name__ == "__main__":
    unittest.main()

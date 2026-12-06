from datetime import date
from app.services.reference_intervals import match_interval


def test_only_unambiguous_configured_intervals_apply():
    config = {
        "unit": "local",
        "strata": [
            {"min_age": 18, "gender": "FEMALE", "high": 7},
            {"max_age": 17, "high": 5},
        ],
    }
    assert (
        match_interval(
            config, {"dob": "2000-12-06", "gender": "FEMALE"}, date(2018, 12, 5)
        )["high"]
        == 5
    )
    assert (
        match_interval(
            config, {"dob": "2000-12-06", "gender": "FEMALE"}, date(2018, 12, 6)
        )["high"]
        == 7
    )
    assert match_interval(config, {"gender": "FEMALE"}, date(2026, 1, 1)) == {}
    assert match_interval({"strata": [{}, {}]}, {}, date.today()) == {}

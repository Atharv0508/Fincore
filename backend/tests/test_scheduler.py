from datetime import UTC, datetime, timedelta

from app.workers.scheduler import lookback_days

NOW = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)


def test_first_sync_looks_back_30_days() -> None:
    assert lookback_days(None, NOW) == 30


def test_recent_sync_uses_the_minimum_window() -> None:
    assert lookback_days(NOW - timedelta(hours=1), NOW) == 7


def test_window_grows_with_downtime_plus_overlap() -> None:
    assert lookback_days(NOW - timedelta(days=10), NOW) == 12


def test_window_is_capped() -> None:
    assert lookback_days(NOW - timedelta(days=400), NOW) == 90


def test_future_timestamp_does_not_go_negative() -> None:
    assert lookback_days(NOW + timedelta(days=3), NOW) == 7

from datetime import datetime, timezone

from newsdigest.config import RuntimeSettings
from newsdigest.scheduler import should_send_now


def test_schedule_sends_during_dst_six_am_hour() -> None:
    settings = RuntimeSettings(github_event_name="schedule")
    decision = should_send_now(
        settings=settings,
        now=datetime(2026, 5, 17, 10, 10, tzinfo=timezone.utc),
    )
    assert decision.should_send


def test_schedule_sends_during_standard_six_am_hour() -> None:
    settings = RuntimeSettings(github_event_name="schedule")
    decision = should_send_now(
        settings=settings,
        now=datetime(2026, 1, 17, 11, 10, tzinfo=timezone.utc),
    )
    assert decision.should_send


def test_schedule_skips_outside_window() -> None:
    settings = RuntimeSettings(github_event_name="schedule")
    decision = should_send_now(
        settings=settings,
        now=datetime(2026, 5, 17, 11, 10, tzinfo=timezone.utc),
    )
    assert not decision.should_send


def test_workflow_dispatch_bypasses_window() -> None:
    settings = RuntimeSettings(github_event_name="workflow_dispatch")
    decision = should_send_now(
        settings=settings,
        now=datetime(2026, 5, 17, 11, 10, tzinfo=timezone.utc),
    )
    assert decision.should_send


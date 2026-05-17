from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from newsdigest.config import RuntimeSettings


@dataclass(frozen=True, slots=True)
class SendWindowDecision:
    should_send: bool
    local_time: datetime
    reason: str
    manual: bool = False


def is_manual_workflow(settings: RuntimeSettings) -> bool:
    return settings.github_event_name == "workflow_dispatch"


def should_send_now(
    *,
    settings: RuntimeSettings,
    timezone_name: str = "America/New_York",
    send_hour: int = 6,
    force: bool = False,
    now: datetime | None = None,
) -> SendWindowDecision:
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    local = now.astimezone(ZoneInfo(timezone_name))

    if force:
        return SendWindowDecision(True, local, "Forced run bypassed send window.", manual=True)
    if is_manual_workflow(settings):
        return SendWindowDecision(True, local, "workflow_dispatch bypassed send window.", manual=True)
    if settings.github_event_name != "schedule":
        return SendWindowDecision(True, local, "Non-scheduled run bypassed send window.", manual=True)
    if local.hour == send_hour:
        return SendWindowDecision(True, local, f"Local time is in the {send_hour}:00 hour.", manual=False)
    return SendWindowDecision(
        False,
        local,
        f"Local time is {local:%Y-%m-%d %H:%M %Z}, outside the configured {send_hour}:00 hour.",
        manual=False,
    )

import re
import uuid
from collections.abc import Sequence

from app.models.enums import MatchStatus
from app.schemas.ai import ActionType, SuggestedAction

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def extract_json(raw: str) -> str:
    """Models sometimes wrap JSON in markdown fences."""
    return _FENCE.sub("", raw.strip()).strip()


def clip(value: str | None, limit: int = 200) -> str | None:
    """Collapse whitespace (kills newline tricks) and cap length of untrusted text."""
    if value is None:
        return None
    value = " ".join(value.split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def sanitize_actions(
    actions: Sequence[SuggestedAction], match_statuses: dict[uuid.UUID, MatchStatus]
) -> list[SuggestedAction]:
    """Drop actions that reference unknown or ineligible matches."""
    safe: list[SuggestedAction] = []
    for action in actions:
        if action.type in (ActionType.CONFIRM_MATCH, ActionType.REJECT_MATCH):
            status = match_statuses.get(action.match_id) if action.match_id else None
            if status is None:
                continue
            if action.type == ActionType.CONFIRM_MATCH and status != MatchStatus.SUGGESTED:
                continue
            if action.type == ActionType.REJECT_MATCH and status not in (
                MatchStatus.SUGGESTED,
                MatchStatus.CONFIRMED,
            ):
                continue
            safe.append(action)
        else:
            safe.append(action.model_copy(update={"match_id": None}))
    return safe

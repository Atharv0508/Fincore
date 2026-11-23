import uuid

from app.agents.sanitize import clip, extract_json, sanitize_actions
from app.models.enums import MatchStatus
from app.schemas.ai import ActionType, SuggestedAction


def _action(type_: ActionType, match_id: uuid.UUID | None = None) -> SuggestedAction:
    return SuggestedAction(type=type_, description="x", match_id=match_id)


def test_extract_json_strips_fences() -> None:
    assert extract_json('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert extract_json('{"a": 1}') == '{"a": 1}'


def test_clip_collapses_whitespace_and_caps_length() -> None:
    assert clip("a\n\n  b\tc") == "a b c"
    assert clip("x" * 500, 50) is not None
    assert len(clip("x" * 500, 50) or "") == 50
    assert clip(None) is None


def test_unknown_match_ids_are_dropped() -> None:
    assert sanitize_actions([_action(ActionType.CONFIRM_MATCH, uuid.uuid4())], {}) == []
    assert sanitize_actions([_action(ActionType.CONFIRM_MATCH, None)], {}) == []


def test_confirm_only_allowed_for_suggested_matches() -> None:
    suggested, confirmed, rejected = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    statuses = {
        suggested: MatchStatus.SUGGESTED,
        confirmed: MatchStatus.CONFIRMED,
        rejected: MatchStatus.REJECTED,
    }
    actions = [
        _action(ActionType.CONFIRM_MATCH, suggested),
        _action(ActionType.CONFIRM_MATCH, confirmed),
        _action(ActionType.REJECT_MATCH, confirmed),
        _action(ActionType.REJECT_MATCH, rejected),
    ]
    kept = sanitize_actions(actions, statuses)
    assert [(a.type, a.match_id) for a in kept] == [
        (ActionType.CONFIRM_MATCH, suggested),
        (ActionType.REJECT_MATCH, confirmed),
    ]


def test_match_id_is_stripped_from_other_actions() -> None:
    [kept] = sanitize_actions([_action(ActionType.RUN_SYNC, uuid.uuid4())], {})
    assert kept.match_id is None

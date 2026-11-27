import uuid

import pytest

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import AuditLog, Invoice, Match, ProposedAction
from app.models.enums import ActorType, MatchStatus, ProposalStatus, ProposalType
from app.services import proposals as proposal_service
from app.services import review


async def _suggested_match(seed):
    conn = await seed.connection()
    user = await seed.user()
    invoice = await seed.invoice(conn)
    payment = await seed.payment(conn, email="someone.else@test.com")
    match = await seed.match(conn, invoice, payment)
    return conn, user, invoice, payment, match


async def _propose_confirm(session, conn, user, match):
    return await proposal_service.create_proposal(
        session, conn.id, user.id, ProposalType.CONFIRM_MATCH, match.id, "amounts match"
    )


async def test_creating_a_proposal_queues_and_logs_it(seed, session) -> None:
    conn, user, _invoice, _payment, match = await _suggested_match(seed)

    result = await _propose_confirm(session, conn, user, match)

    assert result.created is True
    assert (await seed.get(ProposedAction, result.proposal.id)).status == ProposalStatus.PENDING
    assert (await seed.get(Match, match.id)).status == MatchStatus.SUGGESTED  # nothing ran
    [entry] = await seed.rows(AuditLog, AuditLog.connection_id == conn.id)
    assert (entry.action, entry.actor_type) == ("ai.action_proposed", ActorType.AI)


async def test_the_same_proposal_is_not_queued_twice(seed, session) -> None:
    conn, user, _invoice, _payment, match = await _suggested_match(seed)

    first = await _propose_confirm(session, conn, user, match)
    second = await _propose_confirm(session, conn, user, match)

    assert second.created is False
    assert second.proposal.id == first.proposal.id
    assert len(await seed.rows(ProposedAction, ProposedAction.connection_id == conn.id)) == 1


async def test_invalid_proposals_are_refused(seed, session) -> None:
    conn, user, invoice, _payment, _match = await _suggested_match(seed)
    other_payment = await seed.payment(conn, external_id="PAY-2")
    confirmed = await seed.match(conn, invoice, other_payment, status=MatchStatus.CONFIRMED)
    confirm = ProposalType.CONFIRM_MATCH

    with pytest.raises(BadRequestError):  # a match action needs a match id
        await proposal_service.create_proposal(session, conn.id, user.id, confirm, None, "x")
    with pytest.raises(NotFoundError):
        await proposal_service.create_proposal(
            session, conn.id, user.id, confirm, uuid.uuid4(), "x"
        )
    with pytest.raises(BadRequestError, match="confirmed"):  # already decided
        await proposal_service.create_proposal(
            session, conn.id, user.id, confirm, confirmed.id, "x"
        )


async def test_pending_proposals_are_capped(seed, session, monkeypatch) -> None:
    monkeypatch.setattr(proposal_service, "MAX_PENDING", 2)
    conn, user, _invoice, _payment, match = await _suggested_match(seed)

    for action in (ProposalType.RUN_SYNC, ProposalType.RUN_RECONCILE):
        await proposal_service.create_proposal(session, conn.id, user.id, action, None, "x")

    with pytest.raises(BadRequestError, match="too many pending"):
        await _propose_confirm(session, conn, user, match)


async def test_approving_runs_the_action_as_the_approver(seed, session) -> None:
    conn, proposer, invoice, _payment, match = await _suggested_match(seed)
    approver = await seed.user()
    created = await _propose_confirm(session, conn, proposer, match)

    done = await proposal_service.approve_proposal(session, conn.id, created.proposal.id, approver)

    assert done.status == ProposalStatus.APPROVED
    assert done.decided_by == approver.id
    assert done.result == {"match_id": str(match.id), "status": "confirmed"}
    saved = await seed.get(Match, match.id)
    assert (saved.status, saved.decided_by) == (MatchStatus.CONFIRMED, approver.id)
    assert (await seed.get(Invoice, invoice.id)).recon_status.value == "paid"
    entries = await seed.rows(AuditLog, AuditLog.connection_id == conn.id)
    assert {e.action for e in entries} >= {
        "ai.action_proposed",
        "proposal.approved",
        "match.confirmed",
    }

    with pytest.raises(ConflictError):  # decided proposals cannot be decided again
        await proposal_service.approve_proposal(session, conn.id, created.proposal.id, approver)


async def test_a_stale_proposal_fails_cleanly(seed, session) -> None:
    conn, user, _invoice, _payment, match = await _suggested_match(seed)
    created = await _propose_confirm(session, conn, user, match)
    await review.reject_match(session, conn.id, match.id, user)  # a human got there first

    with pytest.raises(ConflictError):
        await proposal_service.approve_proposal(session, conn.id, created.proposal.id, user)

    failed = await seed.get(ProposedAction, created.proposal.id)
    assert failed.status == ProposalStatus.FAILED
    assert "already rejected" in failed.result["error"]
    entries = await seed.rows(AuditLog, AuditLog.connection_id == conn.id)
    assert "proposal.failed" in {e.action for e in entries}


async def test_rejecting_a_proposal_changes_nothing_else(seed, session) -> None:
    conn, user, _invoice, _payment, match = await _suggested_match(seed)
    created = await _propose_confirm(session, conn, user, match)

    rejected = await proposal_service.reject_proposal(session, conn.id, created.proposal.id, user)

    assert rejected.status == ProposalStatus.REJECTED
    assert rejected.decided_by == user.id
    assert (await seed.get(Match, match.id)).status == MatchStatus.SUGGESTED
    with pytest.raises(ConflictError):
        await proposal_service.reject_proposal(session, conn.id, created.proposal.id, user)


async def test_proposals_of_another_connection_are_invisible(seed, session) -> None:
    conn, user, _invoice, _payment, match = await _suggested_match(seed)
    other = await seed.connection()
    created = await _propose_confirm(session, conn, user, match)

    with pytest.raises(NotFoundError):
        await proposal_service.approve_proposal(session, other.id, created.proposal.id, user)
    with pytest.raises(NotFoundError):
        await proposal_service.reject_proposal(session, other.id, created.proposal.id, user)

import uuid
from decimal import Decimal
from typing import Any

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.prompts import SYSTEM_PROMPT, build_user_prompt
from app.agents.sanitize import clip, extract_json, sanitize_actions
from app.core.exceptions import NotFoundError, UpstreamError
from app.integrations.llm.base import LLMClient, LLMError
from app.models import AuditLog, Invoice
from app.models.enums import ActorType, MatchStatus
from app.repositories import reconciliation as recon_repo
from app.repositories import refund as refund_repo
from app.schemas.ai import ExplainFacts, ExplainOut, Explanation

ZERO = Decimal("0")
CANDIDATE_LIMIT = 5


async def _build_context(
    session: AsyncSession, connection_id: uuid.UUID, invoice: Invoice
) -> tuple[ExplainFacts, dict[str, Any], dict[uuid.UUID, MatchStatus]]:
    match_rows, _ = await recon_repo.list_matches_page(
        session, connection_id, status=None, invoice_id=invoice.id, limit=50, offset=0
    )
    refunds = await refund_repo.refunded_by_payment(session, connection_id)
    confirmed_payments = [
        payment
        for match, _inv, payment in match_rows
        if match.status == MatchStatus.CONFIRMED and payment is not None
    ]
    refunded_total = sum((refunds.get(p.id, ZERO) for p in confirmed_payments), ZERO)
    confirmed_total = sum((p.gross_amount for p in confirmed_payments), ZERO) - refunded_total
    outstanding = max(invoice.amount - confirmed_total, ZERO)
    overpaid_by = max(confirmed_total - invoice.amount, ZERO)

    unmatched, _ = await recon_repo.list_payments_page(
        session, connection_id, match_state="unmatched", limit=200, offset=0
    )
    target = outstanding if outstanding > ZERO else invoice.amount
    candidates = sorted(
        (p for p in unmatched if p.currency == invoice.currency),
        key=lambda p: (abs(p.gross_amount - target), str(p.id)),
    )[:CANDIDATE_LIMIT]

    events, _ = await recon_repo.list_audit_page(
        session, connection_id, entity_type="invoice", entity_id=invoice.id, limit=10, offset=0
    )

    facts = ExplainFacts(
        invoice_amount=invoice.amount,
        currency=invoice.currency,
        confirmed_total=confirmed_total,
        outstanding=outstanding,
        overpaid_by=overpaid_by,
        recon_status=invoice.recon_status,
        paypal_status=invoice.status,
        pending_suggestions=sum(1 for m, _i, _p in match_rows if m.status == MatchStatus.SUGGESTED),
        unmatched_candidates=len(candidates),
        refunded_total=refunded_total,
    )
    data: dict[str, Any] = {
        "invoice": {
            "invoice_number": clip(invoice.invoice_number),
            "customer_name": clip(invoice.customer_name),
            "customer_email": clip(invoice.customer_email),
            "issued_at": invoice.issued_at.isoformat() if invoice.issued_at else None,
            "due_at": invoice.due_at.isoformat() if invoice.due_at else None,
        },
        "matches": [
            {
                "match_id": str(match.id),
                "status": match.status.value,
                "confidence": str(match.confidence),
                "reason": clip(match.reason),
                "payment": None
                if payment is None
                else {
                    "amount": str(payment.gross_amount),
                    "currency": payment.currency,
                    "payer_email": clip(payment.payer_email),
                    "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
                },
            }
            for match, _inv, payment in match_rows
        ],
        "candidate_payments": [
            {
                "external_id": clip(p.external_id),
                "amount": str(p.gross_amount),
                "currency": p.currency,
                "payer_email": clip(p.payer_email),
                "paid_at": p.paid_at.isoformat() if p.paid_at else None,
            }
            for p in candidates
        ],
        "recent_events": [
            {
                "action": e.action,
                "at": e.created_at.isoformat(),
                "reason": clip(str((e.after or {}).get("reason", ""))) or None,
            }
            for e in events
        ],
    }
    return facts, data, {match.id: match.status for match, _inv, _pay in match_rows}


async def _ask(llm: LLMClient, user_prompt: str) -> Explanation:
    prompt = user_prompt
    for _ in range(2):
        try:
            raw = await llm.complete_json(SYSTEM_PROMPT, prompt)
        except LLMError as exc:
            raise UpstreamError(str(exc)) from exc
        try:
            return Explanation.model_validate_json(extract_json(raw))
        except ValidationError:
            prompt = (
                user_prompt + "\n\nYour previous reply did not match the required JSON shape. "
                "Reply again with only the JSON object."
            )
    raise UpstreamError("AI response was not valid")


async def explain_invoice(
    session: AsyncSession, connection_id: uuid.UUID, invoice_id: uuid.UUID, llm: LLMClient
) -> ExplainOut:
    invoice = await recon_repo.get_invoice(session, connection_id, invoice_id)
    if invoice is None:
        raise NotFoundError("invoice not found")

    facts, data, match_statuses = await _build_context(session, connection_id, invoice)
    explanation = await _ask(llm, build_user_prompt(facts, data))
    explanation = explanation.model_copy(
        update={
            "suggested_actions": sanitize_actions(explanation.suggested_actions, match_statuses)
        }
    )

    session.add(
        AuditLog(
            connection_id=connection_id,
            actor_type=ActorType.AI,
            action="ai.explanation_generated",
            entity_type="invoice",
            entity_id=invoice.id,
            after={
                "likely_cause": explanation.likely_cause.value,
                "confidence": explanation.confidence,
                "model": llm.model,
            },
        )
    )
    await session.commit()
    return ExplainOut(facts=facts, explanation=explanation, model=llm.model)

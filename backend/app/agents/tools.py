import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.runner import ToolError
from app.agents.sanitize import clip
from app.core.exceptions import AppError
from app.models import PayPalConnection
from app.models.enums import MatchStatus, ProposalType, ReconStatus
from app.repositories import reconciliation as recon_repo
from app.repositories.reconciliation import PaymentMatchState
from app.schemas.agent import ProposalOut
from app.services import proposals as proposal_service
from app.services import summary as summary_service


@dataclass
class ToolContext:
    session: AsyncSession
    connection: PayPalConnection
    user_id: uuid.UUID
    proposals: list[ProposalOut]


class _Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NoArgs(BaseModel):
    model_config = ConfigDict(extra="ignore")


class ListInvoicesArgs(_Args):
    recon_status: ReconStatus | None = None
    search: str | None = Field(default=None, max_length=100)
    limit: int = Field(default=10, ge=1, le=25)


class ListPaymentsArgs(_Args):
    match_state: PaymentMatchState | None = None
    limit: int = Field(default=10, ge=1, le=25)


class ListMatchesArgs(_Args):
    status: MatchStatus | None = None
    invoice_id: uuid.UUID | None = None
    limit: int = Field(default=10, ge=1, le=25)


class ProposeActionArgs(_Args):
    action_type: ProposalType
    match_id: uuid.UUID | None = None
    reason: str = Field(min_length=1, max_length=300)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _brief(exc: ValidationError) -> str:
    return "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())


async def _get_summary(ctx: ToolContext, args: dict[str, Any]) -> dict[str, Any]:
    NoArgs.model_validate(args)
    summary = await summary_service.build_summary(ctx.session, ctx.connection)
    return summary.model_dump(mode="json")


async def _list_invoices(ctx: ToolContext, args: dict[str, Any]) -> dict[str, Any]:
    a = ListInvoicesArgs.model_validate(args)
    rows, total = await recon_repo.list_invoices_page(
        ctx.session,
        ctx.connection.id,
        recon_status=a.recon_status,
        search=a.search,
        limit=a.limit,
        offset=0,
    )
    return {
        "total": total,
        "invoices": [
            {
                "id": str(inv.id),
                "invoice_number": clip(inv.invoice_number),
                "customer_name": clip(inv.customer_name),
                "customer_email": clip(inv.customer_email),
                "amount": str(inv.amount),
                "currency": inv.currency,
                "paypal_status": inv.status,
                "recon_status": inv.recon_status.value,
                "paid_amount": str(paid),
                "issued_at": _iso(inv.issued_at),
            }
            for inv, paid in rows
        ],
    }


async def _list_payments(ctx: ToolContext, args: dict[str, Any]) -> dict[str, Any]:
    a = ListPaymentsArgs.model_validate(args)
    payments, total = await recon_repo.list_payments_page(
        ctx.session, ctx.connection.id, match_state=a.match_state, limit=a.limit, offset=0
    )
    return {
        "total": total,
        "payments": [
            {
                "id": str(p.id),
                "external_id": clip(p.external_id),
                "gross_amount": str(p.gross_amount),
                "fee_amount": str(p.fee_amount),
                "net_amount": str(p.net_amount),
                "currency": p.currency,
                "payer_email": clip(p.payer_email),
                "paid_at": _iso(p.paid_at),
                "invoice_id": str(p.invoice_id) if p.invoice_id else None,
            }
            for p in payments
        ],
    }


async def _list_matches(ctx: ToolContext, args: dict[str, Any]) -> dict[str, Any]:
    a = ListMatchesArgs.model_validate(args)
    rows, total = await recon_repo.list_matches_page(
        ctx.session,
        ctx.connection.id,
        status=a.status,
        invoice_id=a.invoice_id,
        limit=a.limit,
        offset=0,
    )
    return {
        "total": total,
        "matches": [
            {
                "match_id": str(m.id),
                "status": m.status.value,
                "match_type": m.match_type.value,
                "confidence": str(m.confidence),
                "reason": clip(m.reason),
                "invoice": {
                    "id": str(inv.id),
                    "invoice_number": clip(inv.invoice_number),
                    "amount": str(inv.amount),
                    "currency": inv.currency,
                },
                "payment": None
                if p is None
                else {
                    "id": str(p.id),
                    "external_id": clip(p.external_id),
                    "amount": str(p.gross_amount),
                    "currency": p.currency,
                    "payer_email": clip(p.payer_email),
                },
            }
            for m, inv, p in rows
        ],
    }


async def _propose_action(ctx: ToolContext, args: dict[str, Any]) -> dict[str, Any]:
    a = ProposeActionArgs.model_validate(args)
    result = await proposal_service.create_proposal(
        ctx.session, ctx.connection.id, ctx.user_id, a.action_type, a.match_id, a.reason
    )
    out = ProposalOut.model_validate(result.proposal)
    if all(existing.id != out.id for existing in ctx.proposals):
        ctx.proposals.append(out)
    return {
        "proposal_id": str(out.id),
        "status": out.status.value,
        "already_queued": not result.created,
        "note": "Queued for human approval. Nothing has been changed yet.",
    }


Handler = Callable[[ToolContext, dict[str, Any]], Awaitable[dict[str, Any]]]

HANDLERS: dict[str, Handler] = {
    "get_summary": _get_summary,
    "list_invoices": _list_invoices,
    "list_payments": _list_payments,
    "list_matches": _list_matches,
    "propose_action": _propose_action,
}


async def execute_tool(ctx: ToolContext, name: str, args: dict[str, Any]) -> dict[str, Any]:
    handler = HANDLERS.get(name)
    if handler is None:
        raise ToolError(f"unknown tool: {name}")
    try:
        return await handler(ctx, args)
    except ValidationError as exc:
        raise ToolError("invalid arguments: " + _brief(exc)) from exc
    except AppError as exc:
        raise ToolError(exc.message) from exc


def _spec(
    name: str, description: str, properties: dict[str, Any], required: tuple[str, ...] = ()
) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": list(required),
                "additionalProperties": False,
            },
        },
    }


_LIMIT = {"type": "integer", "minimum": 1, "maximum": 25}

TOOL_SPECS: list[dict[str, Any]] = [
    _spec(
        "get_summary",
        "Dashboard numbers: invoice counts by reconciliation status, per-currency totals "
        "(invoiced, outstanding, collected, fees, net), pending suggestions, unmatched payments.",
        {},
    ),
    _spec(
        "list_invoices",
        "List invoices (newest first) with how much of each has been paid. Filter by "
        "reconciliation status, or search invoice number, customer name or email.",
        {
            "recon_status": {"type": "string", "enum": [s.value for s in ReconStatus]},
            "search": {"type": "string"},
            "limit": _LIMIT,
        },
    ),
    _spec(
        "list_payments",
        "List payments (newest first). match_state: 'confirmed' (matched to an invoice), "
        "'suggested' (match awaiting review) or 'unmatched'.",
        {
            "match_state": {"type": "string", "enum": ["confirmed", "suggested", "unmatched"]},
            "limit": _LIMIT,
        },
    ),
    _spec(
        "list_matches",
        "List matches between payments and invoices, highest confidence first. Use status "
        "'suggested' to find matches waiting for review. Every result includes its match_id.",
        {
            "status": {"type": "string", "enum": [s.value for s in MatchStatus]},
            "invoice_id": {"type": "string", "description": "invoice uuid"},
            "limit": _LIMIT,
        },
    ),
    _spec(
        "propose_action",
        "Queue an action for human approval. Nothing is executed. confirm_match and "
        "reject_match need a match_id from list_matches; run_sync and run_reconcile need none.",
        {
            "action_type": {"type": "string", "enum": [t.value for t in ProposalType]},
            "match_id": {"type": "string", "description": "match uuid, if the action needs one"},
            "reason": {"type": "string", "description": "one sentence for the human reviewer"},
        },
        required=("action_type", "reason"),
    ),
]

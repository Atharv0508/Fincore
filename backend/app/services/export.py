import uuid
from datetime import UTC, datetime
from decimal import Decimal
from html import escape
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import metrics
from app.core.telemetry import traced
from app.integrations.email import Attachment, send_email
from app.models import Invoice, Payment, PayPalConnection, User
from app.models.enums import ReconStatus
from app.repositories import reconciliation as recon_repo
from app.services import summary as summary_service
from app.services.export_render import (
    ReportTable,
    day,
    money,
    safe_text,
    to_csv,
    to_pdf,
)

Kind = Literal["invoices", "payments", "exceptions"]
Fmt = Literal["csv", "pdf", "both"]
MAX_ROWS = 5000
PAGE = 500


async def _invoices(
    session: AsyncSession, connection_id: uuid.UUID, status: ReconStatus | None
) -> list[tuple[Invoice, Decimal]]:
    out: list[tuple[Invoice, Decimal]] = []
    offset = 0
    while len(out) < MAX_ROWS:
        rows, total = await recon_repo.list_invoices_page(
            session, connection_id, recon_status=status, search=None, limit=PAGE, offset=offset
        )
        out += rows
        offset += PAGE
        if offset >= total:
            break
    return out[:MAX_ROWS]


async def _payments(
    session: AsyncSession, connection_id: uuid.UUID, state: recon_repo.PaymentMatchState | None
) -> list[Payment]:
    out: list[Payment] = []
    offset = 0
    while len(out) < MAX_ROWS:
        rows, total = await recon_repo.list_payments_page(
            session, connection_id, match_state=state, limit=PAGE, offset=offset
        )
        out += rows
        offset += PAGE
        if offset >= total:
            break
    return out[:MAX_ROWS]


def _invoice_table(name: str, title: str, rows: list[tuple[Invoice, Decimal]]) -> ReportTable:
    return ReportTable(
        name=name,
        title=title,
        headers=[
            "Invoice",
            "Customer",
            "Email",
            "Amount",
            "Paid",
            "Currency",
            "Status",
            "PayPal status",
            "Issued",
            "Due",
        ],
        rows=[
            [
                safe_text(inv.invoice_number),
                safe_text(inv.customer_name),
                safe_text(inv.customer_email),
                money(inv.amount),
                money(paid),
                inv.currency,
                str(inv.recon_status),
                safe_text(inv.status),
                day(inv.issued_at),
                day(inv.due_at),
            ]
            for inv, paid in rows
        ],
    )


def _payment_table(name: str, title: str, rows: list[Payment]) -> ReportTable:
    return ReportTable(
        name=name,
        title=title,
        headers=[
            "Transaction",
            "Payer",
            "Gross",
            "Fee",
            "Net",
            "Currency",
            "PayPal status",
            "Matched to invoice",
            "Paid",
        ],
        rows=[
            [
                safe_text(p.external_id),
                safe_text(p.payer_email),
                money(p.gross_amount),
                money(p.fee_amount),
                money(p.net_amount),
                p.currency,
                safe_text(p.status),
                "yes" if p.invoice_id else "no",
                day(p.paid_at),
            ]
            for p in rows
        ],
    )


async def _tables(session: AsyncSession, connection_id: uuid.UUID, kind: Kind) -> list[ReportTable]:
    if kind == "invoices":
        return [
            _invoice_table("invoices", "Invoices", await _invoices(session, connection_id, None))
        ]
    if kind == "payments":
        return [
            _payment_table("payments", "Payments", await _payments(session, connection_id, None))
        ]
    return [
        _invoice_table(
            "exception-invoices",
            "Invoices with exceptions",
            await _invoices(session, connection_id, ReconStatus.EXCEPTION),
        ),
        _payment_table(
            "unmatched-payments",
            "Unmatched payments",
            await _payments(session, connection_id, "unmatched"),
        ),
    ]


@traced("export.report")
async def send_report(
    session: AsyncSession, user: User, connection: PayPalConnection, kind: Kind, fmt: Fmt
) -> None:
    tables = await _tables(session, connection.id, kind)
    summary = await summary_service.build_summary(session, connection)
    now = datetime.now(UTC)
    stamp = now.date().isoformat()
    title = f"FinCore {kind} report"
    subtitle = f"{connection.label} · generated {now:%Y-%m-%d %H:%M} UTC"

    lines = [
        "Invoices: " + ", ".join(f"{k} {v}" for k, v in sorted(summary.invoices_by_status.items())),
        f"Matches awaiting review: {summary.pending_suggestions} · "
        f"Unmatched payments: {summary.unmatched_payments}",
    ] + [
        f"{t.currency}: invoiced {t.invoiced}, outstanding {t.outstanding}, "
        f"collected {t.collected_gross}, fees {t.fees}, net {t.collected_net}"
        for t in summary.totals
    ]

    attachments: list[Attachment] = []
    if fmt in ("csv", "both"):
        attachments += [Attachment(f"fincore-{t.name}-{stamp}.csv", to_csv(t)) for t in tables]
    if fmt in ("pdf", "both"):
        attachments.append(
            Attachment(f"fincore-{kind}-{stamp}.pdf", to_pdf(title, subtitle, lines, tables))
        )

    counts = ", ".join(f"{len(t.rows)} {t.title.lower()}" for t in tables)
    body = f"Your {kind} report for {connection.label} is attached ({counts})."
    await send_email(
        to=user.email,
        subject=f"Your FinCore report: {connection.label}",
        text=body,
        html=(
            f'<p>{escape(body)}</p><p style="color:#4B5F59">Generated {now:%Y-%m-%d %H:%M} UTC.</p>'
        ),
        attachments=attachments,
    )
    metrics.EXPORTS.add(1, {"kind": kind, "format": fmt})

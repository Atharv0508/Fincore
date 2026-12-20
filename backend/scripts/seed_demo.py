"""Create or reset the read-only demo account with sample data."""

import asyncio
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import delete, select

from app.core.database import async_session
from app.core.security import encrypt_secret
from app.models import Invoice, Payment, PayPalConnection, User
from app.models.enums import ConnectionStatus, Environment
from app.services.auth import DEMO_EMAIL
from app.services.reconcile import reconcile_connection

CENT = Decimal("0.01")

# (number, customer, invoice email, amount, days ago issued)
INVOICES = [
    ("INV-0001", "Acme Traders", "billing@acme.example", "1200.00", 40),
    ("INV-0002", "Bluewave Studio", "hello@bluewave.example", "450.00", 34),
    ("INV-0003", "Cedar & Co", "accounts@cedar.example", "899.99", 28),
    ("INV-0004", "Delta Logistics", "ap@delta-logistics.example", "2300.00", 21),
    ("INV-0005", "Evergreen Labs", "finance@evergreen.example", "780.00", 18),
    ("INV-0006", "Foxglove Design", "studio@foxglove.example", "150.00", 12),
    ("INV-0007", "Granite Works", "office@granite.example", "600.00", 45),
]

# (transaction id, payer email, gross, days ago paid)
PAYMENTS = [
    ("DEMO-TX-001", "billing@acme.example", "1200.00", 38),  # exact match
    ("DEMO-TX-002", "hello@bluewave.example", "450.00", 32),  # exact match
    ("DEMO-TX-003", "accounts@cedar.example", "899.99", 26),  # exact match
    ("DEMO-TX-004", "payments@delta-group.example", "2300.00", 19),  # other email: needs review
    ("DEMO-TX-005", "finance@evergreen.example", "400.00", 15),  # part payment
    ("DEMO-TX-006", "random.buyer@mail.example", "75.00", 9),  # no invoice
]


def money(value: str | Decimal) -> Decimal:
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


async def main() -> None:
    now = datetime.now(UTC)
    async with async_session() as session:
        user = (
            await session.execute(select(User).where(User.email == DEMO_EMAIL))
        ).scalar_one_or_none()
        if user is None:
            user = User(email=DEMO_EMAIL, name="Demo user")
            session.add(user)
        user.is_demo = True
        user.is_active = True
        user.email_verified_at = user.email_verified_at or now
        user.password_hash = None  # nobody can sign in with a password
        user.google_sub = None
        await session.flush()

        await session.execute(delete(PayPalConnection).where(PayPalConnection.user_id == user.id))
        connection = PayPalConnection(
            user_id=user.id,
            label="Demo store (sample data)",
            environment=Environment.SANDBOX,
            client_id="demo-not-a-real-client-id",
            client_secret_encrypted=encrypt_secret("demo-not-a-real-secret"),
            status=ConnectionStatus.ACTIVE,
            last_synced_at=now,
        )
        session.add(connection)
        await session.flush()

        for number, customer, email, amount, days_ago in INVOICES:
            issued = now - timedelta(days=days_ago)
            session.add(
                Invoice(
                    connection_id=connection.id,
                    external_id=f"DEMO-{number}",
                    invoice_number=number,
                    customer_name=customer,
                    customer_email=email,
                    amount=money(amount),
                    currency="USD",
                    status="SENT",
                    issued_at=issued,
                    due_at=issued + timedelta(days=14),
                )
            )
        for tx_id, email, gross, days_ago in PAYMENTS:
            gross_amount = money(gross)
            fee = money(gross_amount * Decimal("0.029") + Decimal("0.30"))
            session.add(
                Payment(
                    connection_id=connection.id,
                    external_id=tx_id,
                    gross_amount=gross_amount,
                    fee_amount=fee,
                    net_amount=gross_amount - fee,
                    currency="USD",
                    status="COMPLETED",
                    payer_email=email,
                    paid_at=now - timedelta(days=days_ago),
                )
            )
        await session.commit()

        result = await reconcile_connection(session, connection.id)
        await session.commit()
        print(
            f"Demo ready: {len(INVOICES)} invoices, {len(PAYMENTS)} payments; "
            f"auto-confirmed {result.auto_confirmed}, suggested {result.suggested}, "
            f"unmatched payments {result.unmatched_payments}"
        )


if __name__ == "__main__":
    asyncio.run(main())

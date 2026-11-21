import asyncio
import os

from sqlalchemy import select

from app.core.database import async_session
from app.core.security import encrypt_secret
from app.models import PayPalConnection, User
from app.models.enums import Environment


async def main() -> None:
    async with async_session() as session:
        user = (
            await session.execute(select(User).where(User.email == "dev@fincore.local"))
        ).scalar_one_or_none()
        if user is None:
            user = User(email="dev@fincore.local", name="Dev User")
            session.add(user)
            await session.flush()

        conn = PayPalConnection(
            user_id=user.id,
            label="PayPal Sandbox",
            environment=Environment.SANDBOX,
            client_id=os.environ["PAYPAL_CLIENT_ID"],
            client_secret_encrypted=encrypt_secret(os.environ["PAYPAL_CLIENT_SECRET"]),
            webhook_id=os.environ.get("PAYPAL_WEBHOOK_ID") or None,
        )
        session.add(conn)
        await session.commit()
        print(f"connection_id={conn.id}")


if __name__ == "__main__":
    asyncio.run(main())

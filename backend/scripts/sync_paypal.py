import argparse
import asyncio
import uuid

from app.core.database import async_session
from app.services.sync import sync_connection


async def main(connection_id: uuid.UUID, days: int) -> None:
    async with async_session() as session:
        print(await sync_connection(session, connection_id, days=days))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("connection_id", type=uuid.UUID)
    parser.add_argument("--days", type=int, default=30)
    args = parser.parse_args()
    asyncio.run(main(args.connection_id, args.days))

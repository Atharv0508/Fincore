import asyncio
import sys
import uuid

from app.core.database import async_session
from app.services.reconcile import reconcile_connection


async def main(connection_id: uuid.UUID) -> None:
    async with async_session() as session:
        print(await reconcile_connection(session, connection_id))


if __name__ == "__main__":
    asyncio.run(main(uuid.UUID(sys.argv[1])))

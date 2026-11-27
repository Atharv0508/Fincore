import uuid

import pytest

from app.core.exceptions import ConflictError
from app.services import refresh

CID = uuid.uuid4()


def patch_lease(monkeypatch: pytest.MonkeyPatch, *, acquired: bool) -> list[str]:
    calls: list[str] = []

    async def acquire(connection_id: uuid.UUID) -> bool:
        calls.append("acquire")
        return acquired

    async def release(connection_id: uuid.UUID) -> None:
        calls.append("release")

    monkeypatch.setattr(refresh, "_acquire_lease", acquire)
    monkeypatch.setattr(refresh, "_release_lease", release)
    return calls


async def test_lease_is_released_after_use(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = patch_lease(monkeypatch, acquired=True)
    async with refresh.connection_lease(CID):
        pass
    assert calls == ["acquire", "release"]


async def test_lease_is_released_when_the_work_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = patch_lease(monkeypatch, acquired=True)
    with pytest.raises(RuntimeError):
        async with refresh.connection_lease(CID):
            raise RuntimeError("boom")
    assert calls == ["acquire", "release"]


async def test_conflict_when_lease_is_held(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = patch_lease(monkeypatch, acquired=False)
    with pytest.raises(ConflictError):
        async with refresh.connection_lease(CID):
            raise AssertionError("must not run")
    assert calls == ["acquire"]


async def test_refresh_is_skipped_when_lease_is_held(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = patch_lease(monkeypatch, acquired=False)
    assert await refresh.refresh_connection(CID) is None
    assert calls == ["acquire"]

import pytest

from app.core.telemetry import setup_telemetry, telemetry_enabled, traced


def test_telemetry_is_off_without_an_endpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    assert not telemetry_enabled()
    setup_telemetry("test")  # must not raise or touch the database


async def test_traced_returns_the_value_and_calls_the_hook() -> None:
    seen: list[int] = []

    @traced("t", on_result=seen.append)
    async def add_one(x: int) -> int:
        return x + 1

    assert await add_one(1) == 2
    assert seen == [2]


async def test_traced_propagates_exceptions() -> None:
    @traced("t")
    async def boom() -> None:
        raise ValueError("nope")

    with pytest.raises(ValueError):
        await boom()


async def test_a_failing_metric_hook_does_not_break_the_call() -> None:
    def bad_hook(_: int) -> None:
        raise RuntimeError("metrics are down")

    @traced("t", on_result=bad_hook)
    async def value() -> int:
        return 7

    assert await value() == 7

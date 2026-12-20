import functools
import logging
import os
from collections.abc import Awaitable, Callable
from typing import Any, Protocol

from fastapi import FastAPI
from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

logger = logging.getLogger(__name__)
tracer = trace.get_tracer("fincore")


class _AsyncDecorator(Protocol):
    def __call__[**P, R](self, fn: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]: ...


def telemetry_enabled() -> bool:
    return bool(os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"))


def setup_telemetry(service_name: str, app: FastAPI | None = None) -> None:
    """Turn on tracing and metrics. A no-op unless OTEL_EXPORTER_OTLP_ENDPOINT is set.

    The exporters read the standard OTEL_EXPORTER_OTLP_* environment variables
    (endpoint, headers, protocol), so no credentials appear in code.
    """
    if not telemetry_enabled():
        logger.info("telemetry disabled (OTEL_EXPORTER_OTLP_ENDPOINT not set)")
        return

    from app.core.database import engine  # imported late so tests never touch it

    resource = Resource.create(
        {
            "service.name": service_name,
            "deployment.environment": os.environ.get("APP_ENV", "development"),
        }
    )
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(tracer_provider)

    reader = PeriodicExportingMetricReader(OTLPMetricExporter(), export_interval_millis=30_000)
    metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[reader]))

    HTTPXClientInstrumentor().instrument()
    SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine)
    if app is not None:
        FastAPIInstrumentor.instrument_app(app, excluded_urls="health")
    logger.info("telemetry enabled for %s", service_name)


def traced(name: str, on_result: Callable[[Any], None] | None = None) -> _AsyncDecorator:
    """Wrap an async function in a span, and optionally record metrics from its result."""

    def decorator[**P, R](fn: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @functools.wraps(fn)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            with tracer.start_as_current_span(name):  # records exceptions automatically
                result = await fn(*args, **kwargs)
                if on_result is not None:
                    try:
                        on_result(result)
                    except Exception:  # metrics must never break a request
                        logger.exception("metric hook failed for %s", name)
                return result

        return wrapper

    return decorator

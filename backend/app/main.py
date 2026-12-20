from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import agent, auth, connections, exports, reconciliation, webhooks
from app.core.config import settings
from app.core.exceptions import AppError
from app.core.logging import setup_logging
from app.core.telemetry import setup_telemetry

setup_logging()
app = FastAPI(title="FinCore")
setup_telemetry("fincore-api", app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(connections.router)
app.include_router(webhooks.router)
app.include_router(reconciliation.router)
app.include_router(agent.router)
app.include_router(exports.router)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code, content={"error": exc.code, "message": exc.message}
    )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}

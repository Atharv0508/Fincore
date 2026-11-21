from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import webhooks
from app.core.exceptions import AppError

app = FastAPI(title="FinCore")
app.include_router(webhooks.router)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code, content={"error": exc.code, "message": exc.message}
    )


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}

from fastapi import FastAPI

app = FastAPI(title="FinCore")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}

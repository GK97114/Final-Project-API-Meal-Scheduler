from fastapi import FastAPI

app = FastAPI(
    title="Diet Scheduler API",
    version="0.1.0",
)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}

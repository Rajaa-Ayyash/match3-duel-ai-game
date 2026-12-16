
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv(
    Path(__file__).resolve().parent / ".env"
)

from routes.chat_routes import router as chat_router
from routes.health_routes import router as health_router
from routes.analysis_routes import router as analysis_router


app = FastAPI(
    title="Match-3 Duel AI Backend",
    description=(
        "A locally hosted hybrid AI backend for Match-3 Duel, "
        "powered by Qwen and Ollama. "
        "Provides a knowledge-grounded game assistant, "
        "deterministic game calculations, input and output "
        "guardrails, and personalized post-match analysis "
        "using constrained evidence selection, structured "
        "output validation, and automatic fallback."
    ),
    version="1.0.0"
)


app.include_router(chat_router)
app.include_router(health_router)
app.include_router(analysis_router)


@app.get("/", tags=["System"])
async def root():

    return {
        "service": "Match-3 Duel AI Backend",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs"
    }

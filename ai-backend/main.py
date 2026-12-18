import asyncio
import logging
import os

from contextlib import asynccontextmanager, suppress
from pathlib import Path

import httpx

from dotenv import load_dotenv
from fastapi import FastAPI

load_dotenv(
    Path(__file__).resolve().parent / ".env"
)

from routes.chat_routes import router as chat_router
from routes.health_routes import router as health_router
from routes.analysis_routes import router as analysis_router
from routes.voice_routes import router as voice_router


logger = logging.getLogger(__name__)


async def preload_model():

    base_url = os.getenv(
        "OLLAMA_BASE_URL",
        "http://localhost:11434"
    ).rstrip("/")

    model = os.getenv(
        "OLLAMA_MODEL",
        "match3-assistant"
    )

    logger.info("Preloading AI model: %s", model)

    try:

        async with httpx.AsyncClient(timeout=120.0) as client:

            response = await client.post(
                f"{base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": "",
                    "stream": False,
                    "keep_alive": "15m",
                    "options": {
                        "num_ctx": 4096
                    }
                }
            )

            response.raise_for_status()

            result = response.json()

            if result.get("done") is not True:
                raise RuntimeError(
                    "Model preload did not complete."
                )

        logger.info(
            "AI model preloaded successfully: %s",
            model
        )

    except (
        httpx.HTTPError,
        ValueError,
        RuntimeError
    ) as exc:

        logger.warning(
            "Model preloading failed. "
            "Backend remains available. Error: %s",
            exc
        )


@asynccontextmanager
async def lifespan(app: FastAPI):

    preload_task = asyncio.create_task(
        preload_model()
    )

    try:

        yield

    finally:

        if not preload_task.done():
            preload_task.cancel()

        with suppress(asyncio.CancelledError):
            await preload_task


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
    version="1.0.0",
    lifespan=lifespan
)


app.include_router(chat_router)
app.include_router(health_router)
app.include_router(analysis_router)
app.include_router(voice_router)


@app.get("/", tags=["System"])
async def root():

    return {
        "service": "Match-3 Duel AI Backend",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs"
    }
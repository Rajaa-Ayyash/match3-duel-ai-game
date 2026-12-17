import logging

from fastapi import APIRouter, HTTPException

from models.chat_models import ChatRequest, ChatResponse
from services.ollama_service import ollama_service


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1",
    tags=["AI Assistant"]
)


@router.post(
    "/chat",
    response_model=ChatResponse
)
async def chat(request: ChatRequest) -> ChatResponse:

    try:

        if request.history:

            history = [
                message.model_dump()
                for message in request.history
            ]

            answer = await ollama_service.generate_response(
                request.question,
                history=history
            )

        else:

            answer = await ollama_service.generate_response(
                request.question
            )

        return ChatResponse(answer=answer)

    except RuntimeError as error:

        logger.exception("AI assistant request failed.")

        raise HTTPException(
            status_code=503,
            detail="AI assistant is temporarily unavailable."
        ) from error
from typing import Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):

    role: Literal["user", "assistant"]

    content: str = Field(
        ...,
        min_length=1,
        max_length=4000
    )


class ChatRequest(BaseModel):

    question: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="The player's current question."
    )

    history: list[ChatMessage] = Field(
        default_factory=list,
        max_length=10,
        description="Recent conversation messages."
    )


class ChatResponse(BaseModel):

    answer: str = Field(
        ...,
        description="The AI assistant's response."
    )


class HealthResponse(BaseModel):

    status: str
    service: str
    version: str
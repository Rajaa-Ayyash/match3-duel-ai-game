from pydantic import BaseModel, Field


class ChatRequest(BaseModel):

    question: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="The player's question."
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

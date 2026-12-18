from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TranscriptionResponse(BaseModel):

    model_config = ConfigDict(extra="forbid")

    text: str

    language: Literal["en", "ar"]


class SynthesisRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    text: str = Field(
        min_length=1,
        max_length=4000
    )

    language: Literal["auto", "en", "ar"] = "auto"

from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator
)


SelectionStatus = Literal[
    "answered",
    "unknown",
    "out_of_scope",
    "unfair"
]


class KnowledgeSelection(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    status: SelectionStatus

    selected_facts: list[str] = Field(
        ...,
        max_length=3
    )

    @model_validator(mode="after")
    def validate_selection(self) -> Self:

        if self.status == "answered":

            if not self.selected_facts:

                raise ValueError(
                    "Answered selections require at least one fact."
                )

        elif self.selected_facts:

            raise ValueError(
                "Non-answered selections must not contain facts."
            )

        for fact_id in self.selected_facts:

            if not fact_id or fact_id != fact_id.strip():

                raise ValueError(
                    "Fact IDs must be non-empty and trimmed."
                )

        if len(self.selected_facts) != len(
            set(self.selected_facts)
        ):

            raise ValueError(
                "Duplicate fact IDs are not allowed."
            )

        return self


import json

from functools import lru_cache
from pathlib import Path

from services.knowledge_catalog_service import (
    knowledge_catalog_service
)


class KnowledgeSelectionPromptService:

    PROMPT_PATH = (
        Path(__file__).resolve().parents[1]
        / "prompts"
        / "knowledge_selection_prompt.txt"
    )

    @staticmethod
    @lru_cache(maxsize=1)
    def load_prompt() -> str:

        path = (
            KnowledgeSelectionPromptService.PROMPT_PATH
        )

        try:

            prompt = path.read_text(
                encoding="utf-8-sig"
            ).strip()

        except (OSError, UnicodeError) as error:

            raise RuntimeError(
                "Unable to load knowledge selection prompt."
            ) from error

        if not prompt:

            raise RuntimeError(
                "Knowledge selection prompt is empty."
            )

        return prompt

    def build_system_prompt(self) -> str:

        instructions = self.load_prompt()

        catalog = (
            knowledge_catalog_service
            .get_selection_catalog()
        )

        if not catalog:

            raise RuntimeError(
                "Knowledge selection catalog is empty."
            )

        serialized_catalog = json.dumps(
            catalog,
            ensure_ascii=False,
            indent=2
        )

        return (
            instructions
            + "\n\nAVAILABLE KNOWLEDGE CATALOG\n\n"
            + serialized_catalog
            + "\n\nSelect facts only from the catalog above."
            + "\nReturn exactly one JSON object."
        )

    def build_messages(
        self,
        question: str
    ) -> list[dict[str, str]]:

        if not isinstance(question, str):

            raise ValueError(
                "Question must be a string."
            )

        question = question.strip()

        if not question:

            raise ValueError(
                "Question must not be empty."
            )

        return [
            {
                "role": "system",
                "content": self.build_system_prompt()
            },
            {
                "role": "user",
                "content": question
            }
        ]

    def clear_cache(self) -> None:

        self.load_prompt.cache_clear()


knowledge_selection_prompt_service = (
    KnowledgeSelectionPromptService()
)

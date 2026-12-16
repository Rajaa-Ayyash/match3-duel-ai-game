
import json

from functools import lru_cache
from pathlib import Path
from typing import get_args

from models.analysis_models import StrengthID


class SelectionPromptService:

    PROMPT_PATH = (
        Path(__file__).resolve().parents[1]
        / "prompts"
        / "evidence_selection_prompt.txt"
    )

    @staticmethod
    @lru_cache(maxsize=1)
    def load_selection_prompt() -> str:

        try:

            prompt = (
                SelectionPromptService.PROMPT_PATH
                .read_text(encoding="utf-8-sig")
                .strip()
            )

        except OSError as exc:

            raise RuntimeError(
                "Unable to load evidence selection prompt."
            ) from exc

        if not prompt:

            raise RuntimeError(
                "Evidence selection prompt cannot be empty."
            )

        return prompt

    def build_system_prompt(self) -> str:

        return self.load_selection_prompt()

    def build_messages(
        self,
        catalog: dict
    ) -> list[dict[str, str]]:

        eligible_strength_ids = [
            evidence_id
            for evidence_id in catalog["observations"]
            if evidence_id in get_args(StrengthID)
        ]

        selection_context = {
            "evidence_catalog": catalog,
            "eligible_strength_ids": eligible_strength_ids
        }

        user_content = (
            "Select and prioritize evidence from "
            "the following catalog:\n\n"
            + json.dumps(
                selection_context,
                indent=2,
                ensure_ascii=False
            )
        )

        return [
            {
                "role": "system",
                "content": self.build_system_prompt()
            },
            {
                "role": "user",
                "content": user_content
            }
        ]


selection_prompt_service = SelectionPromptService()

from pathlib import Path
from functools import lru_cache

from services.knowledge_service import knowledge_service


BASE_DIR = Path(__file__).resolve().parent.parent
PROMPTS_DIR = BASE_DIR / "prompts"


class PromptService:

    @staticmethod
    @lru_cache(maxsize=1)
    def load_assistant_prompt() -> str:
        prompt_path = PROMPTS_DIR / "assistant_prompt.txt"

        return prompt_path.read_text(
            encoding="utf-8-sig"
        ).strip()

    def build_system_prompt(self) -> str:
        instructions = self.load_assistant_prompt()
        knowledge = knowledge_service.get_full_context()

        return (
            f"{instructions}\n\n"
            f"OFFICIAL GAME KNOWLEDGE:\n"
            f"{knowledge}\n\n"
            "Follow the provided game knowledge "
            "when answering the player."
        )

    def build_messages(self, question: str) -> list[dict]:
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


prompt_service = PromptService()

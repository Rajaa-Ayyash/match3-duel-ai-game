import json
from pathlib import Path
from functools import lru_cache
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = BASE_DIR / "knowledge"


class KnowledgeService:

    @staticmethod
    @lru_cache(maxsize=2)
    def _load_json(filename: str) -> dict[str, Any]:
        file_path = KNOWLEDGE_DIR / filename

        try:
            with file_path.open("r", encoding="utf-8-sig") as file:
                data = json.load(file)

            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object.")

            return data

        except FileNotFoundError as error:
            raise RuntimeError(
                f"Knowledge file not found: {filename}"
            ) from error

        except (ValueError, OSError) as error:
            raise RuntimeError(
                f"Unable to load knowledge file: {filename}"
            ) from error

    def get_game_rules(self) -> dict[str, Any]:
        return self._load_json("game_rules.json")

    def get_game_mechanics(self) -> dict[str, Any]:
        return self._load_json("game_mechanics.json")

    def get_full_context(self) -> str:
        knowledge = {
            "game_rules": self.get_game_rules(),
            "game_mechanics": self.get_game_mechanics()
        }

        return json.dumps(
            knowledge,
            ensure_ascii=False,
            indent=2
        )

    def clear_cache(self) -> None:
        self._load_json.cache_clear()


knowledge_service = KnowledgeService()

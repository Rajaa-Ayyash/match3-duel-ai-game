import asyncio
import logging
import os
import re

from pathlib import Path

import httpx

from dotenv import load_dotenv

from services.guardrail_service import guardrail_service
from services.calculation_router import calculation_router
from services.knowledge_router import knowledge_router
from services.language_service import language_service

from services.knowledge_selection_prompt_service import (
    knowledge_selection_prompt_service
)

from services.knowledge_selection_schema_service import (
    knowledge_selection_schema_service
)

from services.knowledge_selection_validation_service import (
    knowledge_selection_validation_service
)

from services.grounded_response_builder_service import (
    grounded_response_builder_service
)

from services.text_normalization_service import (
    text_normalization_service
)


load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("[Lumi AI] %(message)s")
    )
    logger.addHandler(handler)

logger.propagate = False


class OllamaService:

    MAX_ATTEMPTS = 2
    MAX_OUTPUT_TOKENS = 256
    CONTEXT_SIZE = 8192
    MAX_HISTORY_MESSAGES = 10

    FOLLOWUP_PATTERNS = (
        re.compile(
            r"(?:what if i match|what if i matched)"
            r"\s+(\d+)(?:\s+tiles?)?"
            r"(?:\s+instead)?\s*\??"
        ),

        re.compile(
            r"(?:what about|how about)"
            r"\s+(\d+)\s+tiles?\s*\??"
        ),

        re.compile(
            r"(?:\u0648\u0644\u0648|\u0644\u0648|"
            r"\u0637\u064a\u0628\s+\u0644\u0648)\s+"
            r"(?:\u062c\u0645\u0639\u062a|"
            r"\u0637\u0627\u0628\u0642\u062a|"
            r"\u0637\u0627\u0628\u0642\u062a\u0647\u0645)"
            r"\s+(\d+)"
            r"(?:\s+\u0642\u0637\u0639)?"
            r"(?:\s+\u0628\u062f\u0644\u0647\u0645)?"
            r"\s*\??"
        )
    )

    TILE_COUNT_PATTERNS = (
        re.compile(
            r"(?P<count>\d+)"
            r"(?=\s+(?:fire|water|nature|lightning|magic)"
            r"\s+tiles?\b)"
        ),

        re.compile(
            r"(?P<count>\d+)"
            r"(?=\s+\u0642\u0637\u0639\s+"
            r"(?:\u0645\u0646\s+)?"
            r"(?:"
            r"\u0627\u0644\u0646\u0627\u0631|"
            r"\u0646\u0627\u0631|"
            r"\u0627\u0644\u0645\u0627\u0621|"
            r"\u0645\u0627\u0621|"
            r"\u0627\u0644\u0637\u0628\u064a\u0639\u0629|"
            r"\u0637\u0628\u064a\u0639\u0629|"
            r"\u0627\u0644\u0628\u0631\u0642|"
            r"\u0628\u0631\u0642|"
            r"\u0627\u0644\u0633\u062d\u0631|"
            r"\u0633\u062d\u0631|"
            r"fire|water|nature|lightning|magic"
            r")\b)"
        )
    )

    RESOURCE_NAMES = {
        "health": "health",
        "shield": "shield",
        "mana": "mana",
        "hp": "health",
        "صحة": "health",
        "الصحة": "health",
        "صحتي": "health",
        "درع": "shield",
        "الدرع": "shield",
        "درعي": "shield",
        "مانا": "mana",
        "المانا": "mana",
        "ماناي": "mana"
    }

    RESOURCE_VALUE_PATTERNS = (
        re.compile(
            r"(?<!\w)"
            r"(?P<resource>health|shield|mana|hp|"
            r"صحتي|الصحة|صحة|درعي|الدرع|درع|"
            r"ماناي|المانا|مانا)"
            r"\s*(?:is|was|were|=|:)?\s*"
            r"(?P<value>-?\d+)(?!\w)"
        ),

        re.compile(
            r"(?<!\w)(?P<value>-?\d+)\s+"
            r"(?P<resource>health|shield|mana|hp|"
            r"الصحة|صحة|الدرع|درع|المانا|مانا)"
            r"(?!\w)"
        )
    )

    def __init__(self):

        self.base_url = os.getenv(
            "OLLAMA_BASE_URL",
            "http://localhost:11434"
        )

        self.model = os.getenv(
            "OLLAMA_MODEL",
            "match3-assistant"
        )

        self.timeout = 120.0

    def _validate_answer(
        self,
        answer: str,
        language: str
    ) -> str | None:

        if not isinstance(answer, str):
            return None

        if not answer.strip():
            return None

        validated = guardrail_service.validate_output(
            answer
        )

        localized = guardrail_service.localize_response(
            validated,
            language
        )

        if not language_service.is_valid_response(
            localized,
            language
        ):
            return None

        return localized

    def _extract_followup_count(
        self,
        question: str
    ) -> int | None:

        normalized = (
            text_normalization_service.normalize(
                question,
                convert_number_words=True
            )
        )

        for pattern in self.FOLLOWUP_PATTERNS:

            match = pattern.fullmatch(normalized)

            if match is not None:
                return int(match.group(1))

        return None

    def _extract_followup_updates(
        self,
        question: str
    ) -> dict[str, int]:

        text = text_normalization_service.normalize(
            question,
            convert_number_words=True
        )

        count = self._extract_followup_count(text)

        if count is not None:
            return {"tiles": count}

        # Require an explicit hypothetical follow-up.
        prefix = re.match(
            r"^(?:what if|and if|how about|what about|"
            r"طيب لو|ولو|لو|اذا)\s+",
            text
        )

        if prefix is None:
            return {}

        body = text[prefix.end():].strip()
        body = body.rstrip("?.").strip()

        clauses = re.split(
            r"\s+and\s+|\s+و\s*",
            body
        )

        updates = {}

        for clause in clauses:

            clause = clause.strip()

            resource_match = re.fullmatch(
                r"(?:(?:my|the)\s+)?"
                r"(health|shield|mana|hp|"
                r"صحتي|الصحة|صحة|"
                r"درعي|الدرع|درع|"
                r"ماناي|المانا|مانا)"
                r"\s*(?:is|was|were|صار|كانت|كان)?"
                r"\s+(-?\d+)"
                r"(?:\s+instead)?",
                clause
            )

            if resource_match:

                resource = self.RESOURCE_NAMES[
                    resource_match.group(1)
                ]

                if resource in updates:
                    return {}

                updates[resource] = int(
                    resource_match.group(2)
                )

                continue

            tile_match = re.fullmatch(
                r"(?:i match|i matched|"
                r"جمعت|طابقت|طابقتهم)"
                r"\s+(-?\d+)"
                r"(?:\s+tiles?|\s+قطع)?"
                r"(?:\s+instead|\s+بدلهم)?",
                clause
            )

            if tile_match:

                if "tiles" in updates:
                    return {}

                updates["tiles"] = int(
                    tile_match.group(1)
                )

                continue

            # Never silently ignore unknown clauses.
            return {}

        return updates


    def _apply_followup_updates(
        self,
        previous: str,
        updates: dict[str, int]
    ) -> str | None:

        text = text_normalization_service.normalize(
            previous,
            convert_number_words=True
        )

        replacements = []

        for field, value in updates.items():

            spans = set()

            if field == "tiles":

                for pattern in self.TILE_COUNT_PATTERNS:

                    for match in pattern.finditer(text):

                        spans.add(
                            match.span("count")
                        )

            else:

                for pattern in self.RESOURCE_VALUE_PATTERNS:

                    for match in pattern.finditer(text):

                        resource = self.RESOURCE_NAMES[
                            match.group("resource")
                        ]

                        if resource == field:

                            spans.add(
                                match.span("value")
                            )

            # Reject missing or ambiguous parameters.
            if len(spans) != 1:
                return None

            start, end = next(iter(spans))

            replacements.append(
                (start, end, str(value))
            )

        # Replace from right to left to preserve offsets.
        replacements.sort(
            key=lambda item: item[0],
            reverse=True
        )

        previous_start = len(text)

        for start, end, value in replacements:

            if end > previous_start:
                return None

            text = (
                text[:start]
                + value
                + text[end:]
            )

            previous_start = start

        if guardrail_service.validate_input(text) is not None:
            return None

        if calculation_router.try_calculate(text) is None:
            return None

        return text


    def _get_previous_question(
        self,
        history: list[dict] | None
    ) -> str | None:

        if not history:
            return None

        context = None

        # Replay the conversation chronologically.
        for message in history[-self.MAX_HISTORY_MESSAGES:]:

            if not isinstance(message, dict):
                continue

            if message.get("role") != "user":
                continue

            content = message.get("content")

            if not isinstance(content, str):
                context = None
                continue

            content = content.strip()

            if not content or len(content) > 500:
                context = None
                continue

            if guardrail_service.validate_input(content) is not None:
                context = None
                continue

            updates = self._extract_followup_updates(
                content
            )

            if updates:

                if context is not None:

                    context = self._apply_followup_updates(
                        context,
                        updates
                    )

                continue

            if calculation_router.try_calculate(content) is not None:

                context = content

            else:

                # An unrelated question resets context.
                context = None

        return context


    def _resolve_calculation_followup(
        self,
        question: str,
        history: list[dict] | None
    ) -> str | None:

        updates = self._extract_followup_updates(
            question
        )

        if not updates:
            return None

        previous = self._get_previous_question(
            history
        )

        if previous is None:
            return None

        return self._apply_followup_updates(
            previous,
            updates
        )


    def _get_context_clarification(
        self,
        language: str
    ) -> str:

        if language == "ar":

            return (
                "أحتاج إلى تفاصيل السؤال الحسابي. "
                "ما نوع القطع وعددها، وما قيمة "
                "الصحة أو الدرع أو المانا ذات الصلة؟"
            )

        return (
            "I need more details about the calculation. "
            "Which type of tiles are you matching, "
            "how many, and what is the relevant "
            "health, shield, or mana value?"
        )

    async def generate_response(
        self,
        question: str,
        history: list[dict] | None = None
    ) -> str:

        language = language_service.detect_language(
            question or ""
        )

        # 1. Input guardrails

        rejection = guardrail_service.validate_input(
            question
        )

        if rejection is not None:

            logger.info(
                "Chat response source: guardrail"
            )

            return guardrail_service.localize_response(
                rejection,
                language
            )

        # 2. Contextual calculation routing

        updates = self._extract_followup_updates(
            question
        )

        if updates:

            resolved_question = (
                self._resolve_calculation_followup(
                    question,
                    history
                )
            )

            if resolved_question is not None:

                calculation = (
                    calculation_router.try_calculate(
                        resolved_question
                    )
                )

                if calculation is not None:

                    validated = self._validate_answer(
                        calculation,
                        language
                    )

                    if validated is not None:

                        logger.info(
                            "Chat response source: "
                            "contextual_calculation"
                        )

                        return validated

            logger.info(
                "Chat response source: "
                "context_clarification"
            )

            return self._get_context_clarification(
                language
            )

        # 3. Deterministic calculation routing

        calculation = calculation_router.try_calculate(
            question
        )

        if calculation is not None:

            validated = self._validate_answer(
                calculation,
                language
            )

            if validated is not None:

                logger.info(
                    "Chat response source: calculation"
                )

                return validated

        # Optional semantic selection of verified answer fragments.
        if os.getenv("SEMANTIC_ANSWERS_ENABLED", "false").lower() == "true":
            from services.semantic_answer_service import semantic_answer
            try:
                answer = await semantic_answer(
                    question, history, language, self.base_url, self.model
                )
                logger.info("Chat response source: semantic_fragments")
                return answer
            except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
                logger.warning("Semantic selection failed; using existing routing.")

        # 4. Direct knowledge routing

        knowledge = knowledge_router.try_answer(
            question
        )

        if knowledge is not None:

            validated = self._validate_answer(
                knowledge,
                language
            )

            if validated is not None:

                logger.info(
                    "Chat response source: knowledge"
                )

                return validated


        # 5. Contextual knowledge routing

        contextual_knowledge = (
            knowledge_router.try_contextual_answer(
                question,
                history
            )
        )

        if contextual_knowledge is not None:

            validated = self._validate_answer(
                contextual_knowledge,
                language
            )

            if validated is not None:

                logger.info(
                    "Chat response source: "
                    "contextual_knowledge"
                )

                return validated

        # 6. Constrained knowledge selection


        try:

            if history:
                messages = (
                    knowledge_selection_prompt_service
                    .build_messages(
                        question,
                        history=history
                    )
                )
            else:
                messages = (
                    knowledge_selection_prompt_service
                    .build_messages(question)
                )

            schema = (
                knowledge_selection_schema_service
                .build_schema()
            )

            async with asyncio.timeout(self.timeout):

                async with httpx.AsyncClient(
                    timeout=self.timeout
                ) as client:

                    for attempt in range(
                        self.MAX_ATTEMPTS
                    ):

                        attempt_messages = [
                            message.copy()
                            for message in messages
                        ]

                        # Retry instructions

                        if attempt > 0:

                            attempt_messages[0][
                                "content"
                            ] += (
                                "\n\nIMPORTANT RETRY INSTRUCTION:\n"
                                "The previous generation was invalid. "
                                "Return exactly one valid JSON object. "
                                "Use only available fact IDs. "
                                "Do not select overlapping facts. "
                                "Follow all status and selection constraints. "
                                "Do not generate free-text answers."
                            )

                        payload = {
                            "model": self.model,
                            "messages": attempt_messages,
                            "stream": False,
                            "format": schema,
                            "options": {
                                "temperature": 0.1,
                                "top_p": 0.9,
                                "num_predict": (
                                    self.MAX_OUTPUT_TOKENS
                                ),
                                "num_ctx": self.CONTEXT_SIZE
                            }
                        }

                        response = await client.post(
                            f"{self.base_url.rstrip('/')}/api/chat",
                            json=payload
                        )

                        response.raise_for_status()

                        # Validate model output

                        try:

                            data = response.json()

                            if (
                                data.get("done_reason") == "length"
                                or data.get("done") is not True
                            ):

                                raise ValueError(
                                    "Incomplete model generation."
                                )

                            content = data["message"]["content"]

                            if (
                                not isinstance(content, str)
                                or not content.strip()
                            ):

                                raise ValueError(
                                    "Empty or invalid model content."
                                )

                            selection = (
                                knowledge_selection_validation_service
                                .validate_json(content)
                            )

                            logger.debug(
                                "Knowledge selection: %s",
                                selection.model_dump_json()
                            )

                            # Build grounded response

                            answer = (
                                grounded_response_builder_service
                                .build_response(
                                    selection,
                                    language
                                )
                            )

                            # Final output validation

                            validated_answer = (
                                self._validate_answer(
                                    answer,
                                    language
                                )
                            )

                            if validated_answer is None:

                                raise ValueError(
                                    "Grounded response validation failed."
                                )

                        except (
                            ValueError,
                            TypeError,
                            KeyError,
                            AttributeError,
                            RuntimeError
                        ) as error:

                            logger.warning(
                                "Knowledge selection attempt %s/%s "
                                "failed. Error type: %s",
                                attempt + 1,
                                self.MAX_ATTEMPTS,
                                type(error).__name__
                            )

                            continue

                        logger.info(
                            "Chat response source: knowledge_selection"
                        )

                        logger.info(
                            "Knowledge selection status: %s; facts: %s",
                            selection.status,
                            selection.selected_facts
                        )

                        return validated_answer

            # Safe fallback

            logger.warning(
                "Knowledge selection failed after all attempts."
            )

            logger.info(
                "Chat response source: fallback"
            )

            return language_service.get_fallback_response(
                language
            )

        except (
            TimeoutError,
            httpx.TimeoutException
        ) as error:

            raise RuntimeError(
                "The AI model took too long to respond."
            ) from error

        except httpx.ConnectError as error:

            raise RuntimeError(
                "Unable to connect to Ollama."
            ) from error

        except httpx.HTTPStatusError as error:

            raise RuntimeError(
                f"Ollama returned HTTP "
                f"{error.response.status_code}."
            ) from error

        except (
            KeyError,
            TypeError,
            ValueError,
            AttributeError
        ) as error:

            raise RuntimeError(
                "Invalid response received from Ollama."
            ) from error

        except httpx.RequestError as error:

            raise RuntimeError(
                "Communication with Ollama failed."
            ) from error


ollama_service = OllamaService()
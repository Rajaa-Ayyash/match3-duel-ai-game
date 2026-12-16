
import asyncio
import logging
import os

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


load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)

logger = logging.getLogger(__name__)


class OllamaService:

    MAX_ATTEMPTS = 2
    MAX_OUTPUT_TOKENS = 256
    CONTEXT_SIZE = 8192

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

    async def generate_response(
        self,
        question: str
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

        # 2. Deterministic calculation routing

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

        # 3. Direct knowledge routing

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

        # 4. Constrained knowledge selection

        try:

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

                        # 5. Retry instructions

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

                        # 6. Validate model output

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

                            # 7. Build grounded response

                            answer = (
                                grounded_response_builder_service
                                .build_response(
                                    selection,
                                    language
                                )
                            )

                            # 8. Final output validation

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

            # 9. Safe fallback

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

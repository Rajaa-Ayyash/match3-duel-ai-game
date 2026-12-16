import os

import httpx

from services.prompt_service import prompt_service
from services.guardrail_service import guardrail_service
from services.calculation_router import calculation_router
from dotenv import load_dotenv
from pathlib import Path


load_dotenv(
    Path(__file__).resolve().parents[1] / ".env"
)

class OllamaService:

    def __init__(self):
        self.base_url = os.getenv(
            "OLLAMA_BASE_URL",
            "http://localhost:11434"
        ).rstrip("/")

        self.model = os.getenv(
            "OLLAMA_MODEL",
            "match3-assistant"
        )

        self.timeout = 120.0

    async def generate_response(self, question: str) -> str:

        # 1. Input Guardrails
        rejection = guardrail_service.validate_input(question)

        if rejection is not None:
            return rejection

        # 2. Deterministic Calculation Routing
        calculated_answer = calculation_router.try_calculate(
            question
        )

        if calculated_answer is not None:
            return guardrail_service.validate_output(
                calculated_answer
            )

        # 3. Build prompt with game knowledge
        messages = prompt_service.build_messages(question)

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 0.1,
                "top_p": 0.9,
                "num_predict": 256,
                "num_ctx": 4096
            }
        }

        # 4. Local LLM inference
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout
            ) as client:

                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json=payload
                )

                response.raise_for_status()

                data = response.json()

                answer = data["message"]["content"].strip()

                if not answer:
                    raise RuntimeError(
                        "The model returned an empty response."
                    )

                # 5. Output Guardrails
                return guardrail_service.validate_output(answer)

        except httpx.TimeoutException as error:
            raise RuntimeError(
                "The AI model took too long to respond."
            ) from error

        except httpx.ConnectError as error:
            raise RuntimeError(
                "Unable to connect to Ollama."
            ) from error

        except httpx.HTTPStatusError as error:
            raise RuntimeError(
                f"Ollama returned HTTP {error.response.status_code}."
            ) from error

        except (KeyError, TypeError, ValueError) as error:
            raise RuntimeError(
                "Invalid response received from Ollama."
            ) from error


ollama_service = OllamaService()
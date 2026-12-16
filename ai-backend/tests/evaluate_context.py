
import asyncio
import json
import sys
import time

from pathlib import Path

import httpx


sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1])
)


from services.ollama_service import ollama_service

from services.knowledge_selection_prompt_service import (
    knowledge_selection_prompt_service as prompt
)

from services.knowledge_selection_schema_service import (
    knowledge_selection_schema_service as schema_service
)

from services.knowledge_selection_validation_service import (
    knowledge_selection_validation_service as validator
)


CONTEXT_SIZE = ollama_service.CONTEXT_SIZE
MAX_OUTPUT_TOKENS = ollama_service.MAX_OUTPUT_TOKENS


TEST_CASES = [
    {
        "id": "CTX01",
        "language": "English",
        "question": (
            "What happens to the countdown "
            "after an unsuccessful swap?"
        )
    },
    {
        "id": "CTX02",
        "language": "Arabic",
        "question": (
            "لو خلص الوقت قبل ما أعمل حركة "
            "شو بصير بدوري؟"
        )
    },
    {
        "id": "CTX03",
        "language": "Mixed",
        "question": (
            "هل بقدر أستخدم Special Attack "
            "وأعمل Swap بنفس الدور؟"
        )
    },
    {
        "id": "CTX04",
        "language": "English",
        "question": (
            "What is the relationship between "
            "health, shield and mana?"
        )
    },
    {
        "id": "CTX05",
        "language": "Arabic",
        "question": (
            "شو تأثير قطع الجليد على الخصم؟"
        )
    },
    {
        "id": "CTX06",
        "language": "Mixed",
        "question": (
            "هل ال Score بحدد الفائز "
            "حتى لو كانت Health أقل؟"
        )
    }
]


def ns_to_seconds(value):

    if value is None:

        return None

    return round(value / 1_000_000_000, 3)


def format_metric(value):

    return value if value is not None else "Unavailable"


async def evaluate_case(client, case):

    messages = prompt.build_messages(
        case["question"]
    )

    payload = {
        "model": ollama_service.model,
        "messages": messages,
        "stream": False,
        "format": schema_service.build_schema(),
        "options": {
            "temperature": 0.1,
            "top_p": 0.9,
            "num_predict": MAX_OUTPUT_TOKENS,
            "num_ctx": CONTEXT_SIZE
        }
    }

    started = time.perf_counter()

    response = await client.post(
        f"{ollama_service.base_url}/api/chat",
        json=payload
    )

    response.raise_for_status()

    data = response.json()

    elapsed = time.perf_counter() - started

    prompt_tokens = data.get("prompt_eval_count")
    output_tokens = data.get("eval_count")

    prompt_duration = ns_to_seconds(
        data.get("prompt_eval_duration")
    )

    generation_duration = ns_to_seconds(
        data.get("eval_duration")
    )

    load_duration = ns_to_seconds(
        data.get("load_duration")
    )

    total_duration = ns_to_seconds(
        data.get("total_duration")
    )

    done_reason = data.get("done_reason")

    content = data["message"]["content"]

    valid_selection = False
    selection = None
    validation_error = None

    try:

        selection = validator.validate_json(
            content
        )

        valid_selection = True

    except (ValueError, TypeError, RuntimeError) as error:

        validation_error = str(error)

    context_usage = None
    remaining_context = None
    output_budget_fits = None

    if isinstance(prompt_tokens, int):

        context_usage = round(
            prompt_tokens / CONTEXT_SIZE * 100,
            2
        )

        remaining_context = (
            CONTEXT_SIZE - prompt_tokens
        )

        output_budget_fits = (
            remaining_context >= MAX_OUTPUT_TOKENS
        )

    tokens_per_second = None

    if output_tokens and generation_duration:

        tokens_per_second = round(
            output_tokens / generation_duration,
            2
        )

    print("\n" + "=" * 75)

    print(f"Case: {case['id']}")
    print(f"Language: {case['language']}")
    print(f"Question: {case['question']}")

    print("\nMODEL OUTPUT")

    print(content)

    print("\nTOKEN METRICS")

    print(f"Context window: {CONTEXT_SIZE}")
    print(f"Maximum output tokens: {MAX_OUTPUT_TOKENS}")
    print(f"Prompt tokens: {format_metric(prompt_tokens)}")
    print(f"Output tokens: {format_metric(output_tokens)}")

    print(
        f"Context usage (%): "
        f"{format_metric(context_usage)}"
    )

    print(
        f"Remaining context: "
        f"{format_metric(remaining_context)}"
    )

    print(
        f"Output budget fits: "
        f"{format_metric(output_budget_fits)}"
    )

    print("\nPERFORMANCE METRICS")

    print(f"Model loading: {format_metric(load_duration)}s")
    print(f"Prompt processing: {format_metric(prompt_duration)}s")
    print(f"Generation: {format_metric(generation_duration)}s")
    print(f"Ollama total: {format_metric(total_duration)}s")
    print(f"Client elapsed: {elapsed:.3f}s")

    print(
        f"Generation tokens/sec: "
        f"{format_metric(tokens_per_second)}"
    )

    print("\nVALIDATION")

    print(f"Done: {data.get('done')}")
    print(f"Done reason: {done_reason}")
    print(f"Valid selection: {valid_selection}")

    if selection:

        print(f"Status: {selection.status}")

        print(
            f"Selected facts: "
            f"{selection.selected_facts}"
        )

    if validation_error:

        print(
            f"Validation error: {validation_error}"
        )

    technical_pass = (
        valid_selection
        and data.get("done") is True
        and done_reason == "stop"
        and output_budget_fits is True
    )

    print(f"Technical pass: {technical_pass}")

    return {
        "id": case["id"],
        "prompt_tokens": prompt_tokens,
        "output_tokens": output_tokens,
        "context_usage": context_usage,
        "remaining_context": remaining_context,
        "elapsed": elapsed,
        "done_reason": done_reason,
        "valid_selection": valid_selection,
        "technical_pass": technical_pass
    }


async def main():

    print("=" * 75)
    print("MATCH-3 DUEL — CONTEXT WINDOW EVALUATION")
    print("=" * 75)

    system_prompt = prompt.build_system_prompt()

    print(f"Model: {ollama_service.model}")
    print(f"Context size: {CONTEXT_SIZE}")
    print(f"Prompt characters: {len(system_prompt)}")
    print(f"Prompt words: {len(system_prompt.split())}")
    print(f"Test cases: {len(TEST_CASES)}")

    results = []
    errors = []

    async with httpx.AsyncClient(
        timeout=ollama_service.timeout
    ) as client:

        for case in TEST_CASES:

            try:

                result = await evaluate_case(
                    client,
                    case
                )

                results.append(result)

            except (
                httpx.HTTPError,
                ValueError,
                TypeError,
                KeyError,
                RuntimeError
            ) as error:

                errors.append({
                    "id": case["id"],
                    "error": str(error)
                })

                print(
                    f"\n{case['id']} ERROR: "
                    f"{error}"
                )

    print("\n" + "=" * 75)
    print("FINAL CONTEXT EVALUATION")
    print("=" * 75)

    passed = sum(
        result["technical_pass"]
        for result in results
    )

    prompt_counts = [
        result["prompt_tokens"]
        for result in results
        if isinstance(result["prompt_tokens"], int)
    ]

    print(f"Total cases: {len(TEST_CASES)}")
    print(f"Completed cases: {len(results)}")
    print(f"Technical passes: {passed}")
    print(f"Technical failures: {len(TEST_CASES) - passed}")
    print(f"Runtime errors: {len(errors)}")

    if prompt_counts:

        maximum = max(prompt_counts)

        print(f"Minimum prompt tokens: {min(prompt_counts)}")
        print(f"Maximum prompt tokens: {maximum}")

        print(
            f"Average prompt tokens: "
            f"{sum(prompt_counts) / len(prompt_counts):.2f}"
        )

        print(
            f"Maximum context usage: "
            f"{maximum / CONTEXT_SIZE * 100:.2f}%"
        )

        print(
            f"Minimum remaining context: "
            f"{CONTEXT_SIZE - maximum}"
        )

    if results:

        average_elapsed = sum(
            result["elapsed"]
            for result in results
        ) / len(results)

        print(
            f"Average response time: "
            f"{average_elapsed:.3f}s"
        )

    truncated = sum(
        result["done_reason"] == "length"
        for result in results
    )

    print(f"Output truncations: {truncated}")

    if errors:

        print("\nERROR DETAILS")

        print(
            json.dumps(
                errors,
                ensure_ascii=False,
                indent=2
            )
        )


if __name__ == "__main__":

    asyncio.run(main())

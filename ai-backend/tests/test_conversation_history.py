import asyncio
import re

import pytest

from services.ollama_service import ollama_service


@pytest.mark.parametrize(
    "questions, expected_values",
    [
        (
            [
                "My health is 80 and I match 4 Nature tiles.",
                "What if I match 6 instead?",
                "What if I match 8 instead?",
                "What if I match 10 instead?"
            ],
            [88, 92, 96, 100]
        ),
        (
            [
                "لو صحتي 70 وجمعت 4 قطع طبيعة شو بتصير صحتي؟",
                "طيب لو جمعت 8؟",
                "طيب لو جمعت 10؟"
            ],
            [78, 86, 90]
        )
    ]
)
def test_multiturn_calculation(questions, expected_values):

    history = []

    for question, expected in zip(
        questions,
        expected_values
    ):

        answer = asyncio.run(
            ollama_service.generate_response(
                question,
                history=history
            )
        )

        assert re.search(
            rf"\b{expected}\b",
            answer
        ), answer

        history.extend([
            {
                "role": "user",
                "content": question
            },
            {
                "role": "assistant",
                "content": answer
            }
        ])


def test_followup_without_history():

    resolved = (
        ollama_service._resolve_calculation_followup(
            "What if I match 6 instead?",
            []
        )
    )

    assert resolved is None


def test_followup_after_topic_change():

    history = [
        {
            "role": "user",
            "content": (
                "My health is 80 and I match "
                "4 Nature tiles."
            )
        },
        {
            "role": "assistant",
            "content": "Your health increases to 88."
        },
        {
            "role": "user",
            "content": "How long is each turn?"
        },
        {
            "role": "assistant",
            "content": "Each turn lasts 30 seconds."
        }
    ]

    resolved = (
        ollama_service._resolve_calculation_followup(
            "What if I match 6 instead?",
            history
        )
    )

    assert resolved is None


def test_original_health_is_preserved():

    history = [
        {
            "role": "user",
            "content": (
                "My health is 80 and I match "
                "4 Nature tiles."
            )
        },
        {
            "role": "assistant",
            "content": "Your health increases to 88."
        }
    ]

    resolved = (
        ollama_service._resolve_calculation_followup(
            "What if I match 6 instead?",
            history
        )
    )

    assert resolved is not None
    assert "health is 80" in resolved
    assert "6 nature tiles" in resolved
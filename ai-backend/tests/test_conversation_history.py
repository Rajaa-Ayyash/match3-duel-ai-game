import asyncio
import re

import pytest

from services.ollama_service import ollama_service


def run_chat(question, history=None):
    return asyncio.run(
        ollama_service.generate_response(
            question,
            history=history or []
        )
    )


def save_exchange(history, question, answer):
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


def initial_health_history():
    return [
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


def changed_topic_history():
    history = initial_health_history()

    save_exchange(
        history,
        "How long is each turn?",
        "Each turn lasts 30 seconds."
    )

    return history


# ==================================================
# Original Conversation Tests
# ==================================================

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
        answer = run_chat(question, history)

        assert re.search(
            rf"\b{expected}\b",
            answer
        ), answer

        save_exchange(history, question, answer)


def test_followup_without_history():
    resolved = (
        ollama_service._resolve_calculation_followup(
            "What if I match 6 instead?",
            []
        )
    )

    assert resolved is None


def test_followup_after_topic_change():
    resolved = (
        ollama_service._resolve_calculation_followup(
            "What if I match 6 instead?",
            changed_topic_history()
        )
    )

    assert resolved is None


def test_original_health_is_preserved():
    resolved = (
        ollama_service._resolve_calculation_followup(
            "What if I match 6 instead?",
            initial_health_history()
        )
    )

    assert resolved is not None
    assert "health is 80" in resolved
    assert "6 nature tiles" in resolved


# ==================================================
# Context Parameter Update Tests
# ==================================================

@pytest.mark.parametrize(
    "questions, expected_fragments",
    [
        (
            [
                "My health is 80 and I match 4 Nature tiles.",
                "What if my health was 60?",
                "And if I match 8 instead?",
                "What if my health is 50 and I match 10?"
            ],
            [
                "from 80 to 88",
                "from 60 to 68",
                "from 60 to 76",
                "from 50 to 70"
            ]
        ),
        (
            [
                "My shield is 10 and I match 4 Water tiles.",
                "What if my shield was 20?",
                "And if I match 3 instead?",
                "What if my shield is 5 and I match 6?"
            ],
            [
                "from 10 to 18",
                "from 20 to 28",
                "from 20 to 26",
                "from 5 to 17"
            ]
        ),
        (
            [
                "My mana is 10 and I match 4 Magic tiles.",
                "What if my mana was 15?",
                "And if I match 6 instead?",
                "What if my mana is 5 and I match 10?"
            ],
            [
                "from 10 to 18",
                "from 15 to 23",
                "from 15 to 27",
                "from 5 to 25"
            ]
        ),
        (
            [
                "لو صحتي 80 وجمعت 4 قطع طبيعة شو بتصير صحتي؟",
                "طيب لو صحتي 60؟",
                "طيب لو جمعت 8؟",
                "طيب لو صحتي 50 وجمعت 10؟"
            ],
            [
                "88 بدلاً من 80",
                "68 بدلاً من 60",
                "76 بدلاً من 60",
                "70 بدلاً من 50"
            ]
        )
    ],
    ids=[
        "english-health",
        "english-shield",
        "english-mana",
        "arabic-health"
    ]
)
def test_context_parameter_updates(
    questions,
    expected_fragments
):
    history = []

    for question, expected in zip(
        questions,
        expected_fragments
    ):
        answer = run_chat(question, history)

        assert expected in answer, (
            f"\nQuestion: {question}"
            f"\nExpected: {expected}"
            f"\nActual: {answer}"
        )

        save_exchange(history, question, answer)


# ==================================================
# Missing Context Clarification Tests
# ==================================================

@pytest.mark.parametrize(
    "question, expected",
    [
        (
            "What if I match 6 instead?",
            "I need more details"
        ),
        (
            "What if my health was 60?",
            "I need more details"
        ),
        (
            "طيب لو جمعت 8؟",
            "أحتاج إلى تفاصيل"
        ),
        (
            "طيب لو صحتي 60؟",
            "أحتاج إلى تفاصيل"
        )
    ],
    ids=[
        "english-missing-tiles-context",
        "english-missing-health-context",
        "arabic-missing-tiles-context",
        "arabic-missing-health-context"
    ]
)
def test_missing_context_clarification(question, expected):
    answer = run_chat(question)

    assert expected in answer, answer


def test_clarification_after_topic_change():
    answer = run_chat(
        "What if I match 6 instead?",
        changed_topic_history()
    )

    assert "I need more details" in answer
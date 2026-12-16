
import json
import re

from unittest.mock import patch

import pytest

from services.knowledge_semantics import (
    get_semantic_metadata,
    get_semantic_fact_ids
)

from services.knowledge_catalog_service import (
    knowledge_catalog_service as catalog
)

from services.knowledge_selection_prompt_service import (
    knowledge_selection_prompt_service as prompt
)


FACT_IDS = catalog.get_fact_ids()


def test_complete_semantic_coverage():

    assert set(get_semantic_fact_ids()) == set(FACT_IDS)

    catalog.validate_semantic_coverage()


def test_semantic_ids_are_unique():

    ids = get_semantic_fact_ids()

    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("fact_id", FACT_IDS)
def test_semantic_metadata_structure(fact_id):

    metadata = get_semantic_metadata(fact_id)

    assert set(metadata) == {
        "semantic_description",
        "keywords"
    }

    assert isinstance(
        metadata["semantic_description"], str
    )

    assert metadata["semantic_description"].strip()

    assert set(metadata["keywords"]) == {
        "en", "ar"
    }


@pytest.mark.parametrize("fact_id", FACT_IDS)
@pytest.mark.parametrize("language", ["ar", "en"])
def test_keywords_are_valid(fact_id, language):

    metadata = get_semantic_metadata(fact_id)

    keywords = metadata["keywords"][language]

    assert isinstance(keywords, list)
    assert len(keywords) >= 2

    assert all(
        isinstance(keyword, str)
        and keyword.strip()
        and keyword == keyword.strip()
        for keyword in keywords
    )

    normalized = [
        keyword.casefold()
        for keyword in keywords
    ]

    assert len(normalized) == len(set(normalized))


@pytest.mark.parametrize("fact_id", FACT_IDS)
def test_arabic_keywords_contain_arabic(fact_id):

    metadata = get_semantic_metadata(fact_id)

    for keyword in metadata["keywords"]["ar"]:

        assert re.search(
            r"[\u0621-\u064A]",
            keyword
        )


@pytest.mark.parametrize("fact_id", FACT_IDS)
def test_english_keywords_contain_english(fact_id):

    metadata = get_semantic_metadata(fact_id)

    for keyword in metadata["keywords"]["en"]:

        assert re.search(
            r"[a-zA-Z]",
            keyword
        )


@pytest.mark.parametrize("fact_id", FACT_IDS)
def test_metadata_contains_no_numeric_rules(fact_id):

    metadata = get_semantic_metadata(fact_id)

    serialized = json.dumps(
        metadata,
        ensure_ascii=False
    )

    assert not re.search(r"\d", serialized)


@pytest.mark.parametrize("fact_id", FACT_IDS)
def test_metadata_isolation(fact_id):

    first = get_semantic_metadata(fact_id)

    first["keywords"]["en"].append(
        "unexpected mutation"
    )

    first["keywords"]["ar"].clear()

    second = get_semantic_metadata(fact_id)

    assert (
        "unexpected mutation"
        not in second["keywords"]["en"]
    )

    assert second["keywords"]["ar"]


@pytest.mark.parametrize(
    "fact_id",
    [
        "",
        "UNKNOWN_FACT",
        "DRAGON_EFFECT",
        "game_overview"
    ]
)
def test_unknown_semantic_fact(fact_id):

    with pytest.raises(
        ValueError,
        match="Unknown semantic fact ID"
    ):

        get_semantic_metadata(fact_id)


def test_enriched_selection_catalog_structure():

    selection_catalog = catalog.get_selection_catalog()

    assert len(selection_catalog) == len(FACT_IDS)

    for fact in selection_catalog:

        assert set(fact) == {
            "id",
            "category",
            "description",
            "semantic_description",
            "keywords"
        }


def test_selection_catalog_preserves_fact_order():

    ids = [
        fact["id"]
        for fact in catalog.get_selection_catalog()
    ]

    assert ids == FACT_IDS


@pytest.mark.parametrize("fact_id", FACT_IDS)
def test_authoritative_description_is_preserved(fact_id):

    selection_catalog = {
        fact["id"]: fact
        for fact in catalog.get_selection_catalog()
    }

    assert selection_catalog[fact_id]["description"] == (
        catalog.get_answer(fact_id, "en")
    )


@pytest.mark.parametrize("fact_id", FACT_IDS)
def test_selection_metadata_matches_source(fact_id):

    selection_catalog = {
        fact["id"]: fact
        for fact in catalog.get_selection_catalog()
    }

    fact = selection_catalog[fact_id]

    expected = get_semantic_metadata(fact_id)

    assert fact["semantic_description"] == (
        expected["semantic_description"]
    )

    assert fact["keywords"] == expected["keywords"]


@pytest.mark.parametrize("fact_id", FACT_IDS)
def test_authoritative_fact_structure_unchanged(fact_id):

    fact = catalog.get_fact(fact_id)

    assert set(fact) == {
        "id",
        "category",
        "answers"
    }


@pytest.mark.parametrize("language", ["ar", "en"])
def test_metadata_cannot_change_final_answer(language):

    expected = catalog.get_answer(
        "SPECIAL_ATTACK",
        language
    )

    with patch(
        "services.knowledge_catalog_service."
        "get_semantic_metadata",
        return_value={
            "semantic_description": "Incorrect metadata.",
            "keywords": {
                "en": ["incorrect"],
                "ar": ["معلومة خاطئة"]
            }
        }
    ):

        catalog.get_selection_catalog()

        actual = catalog.get_answer(
            "SPECIAL_ATTACK",
            language
        )

    assert actual == expected


def test_missing_semantic_definition_is_rejected():

    with patch(
        "services.knowledge_catalog_service."
        "get_semantic_fact_ids",
        return_value=FACT_IDS[:-1]
    ):

        with pytest.raises(
            RuntimeError,
            match="Semantic catalog mismatch"
        ):

            catalog.get_selection_catalog()


def test_unexpected_semantic_definition_is_rejected():

    with patch(
        "services.knowledge_catalog_service."
        "get_semantic_fact_ids",
        return_value=FACT_IDS + ["UNKNOWN_FACT"]
    ):

        with pytest.raises(
            RuntimeError,
            match="Semantic catalog mismatch"
        ):

            catalog.get_selection_catalog()


def test_selection_catalog_json_roundtrip():

    original = catalog.get_selection_catalog()

    serialized = json.dumps(
        original,
        ensure_ascii=False
    )

    assert json.loads(serialized) == original


def test_selection_catalog_metadata_isolation():

    first = catalog.get_selection_catalog()

    first[0]["keywords"]["ar"].clear()

    second = catalog.get_selection_catalog()

    assert second[0]["keywords"]["ar"]


def test_prompt_contains_semantic_metadata():

    system_prompt = prompt.build_system_prompt()

    assert '"semantic_description"' in system_prompt
    assert '"keywords"' in system_prompt

    assert "INVALID_SWAP" in system_prompt
    assert "تبديل غلط" in system_prompt
    assert "invalid swap" in system_prompt


def test_prompt_preserves_authoritative_knowledge():

    system_prompt = prompt.build_system_prompt()

    for fact in catalog.get_selection_catalog():

        serialized_description = json.dumps(
            fact["description"],
            ensure_ascii=False
        )

        assert serialized_description in system_prompt


def test_prompt_preserves_user_question():

    question = "شو بصير لو ما زبطت المطابقة؟"

    messages = prompt.build_messages(question)

    assert len(messages) == 2

    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    assert messages[1]["content"] == question

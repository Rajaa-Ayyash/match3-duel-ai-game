
import pytest

from pydantic import ValidationError

from models.analysis_models import EvidenceSelection


@pytest.fixture
def selection_data():

    return {
        "summary_evidence": "E_TILES",
        "strengths": [
            "E_VALID_SWAPS",
            "E_DAMAGE",
            "E_SPECIAL_ATTACKS"
        ],
        "improvements": [
            "I_INVALID_SWAPS",
            "I_TIMEOUTS"
        ],
        "priority_recommendation": "I_INVALID_SWAPS"
    }


def test_valid_selection(selection_data):

    selection = EvidenceSelection.model_validate(
        selection_data
    )

    assert selection.summary_evidence == "E_TILES"
    assert len(selection.strengths) == 3
    assert len(selection.improvements) == 2


def test_empty_selection():

    selection = EvidenceSelection(
        summary_evidence=None,
        strengths=[],
        improvements=[],
        priority_recommendation=None
    )

    assert selection.summary_evidence is None
    assert selection.strengths == []
    assert selection.improvements == []


def test_unknown_observation(selection_data):

    selection_data["summary_evidence"] = "E_UNKNOWN"

    with pytest.raises(ValidationError):

        EvidenceSelection.model_validate(
            selection_data
        )


def test_unknown_strength(selection_data):

    selection_data["strengths"] = ["E_UNKNOWN"]

    with pytest.raises(ValidationError):

        EvidenceSelection.model_validate(
            selection_data
        )


@pytest.mark.parametrize(
    "invalid_strength",
    [
        "E_ACCURACY",
        "E_MAGIC",
        "I_TIMEOUTS"
    ]
)
def test_ineligible_strength(
    selection_data,
    invalid_strength
):

    selection_data["strengths"] = [
        invalid_strength
    ]

    with pytest.raises(ValidationError):

        EvidenceSelection.model_validate(
            selection_data
        )


def test_unknown_improvement(selection_data):

    selection_data["improvements"] = ["I_UNKNOWN"]

    with pytest.raises(ValidationError):

        EvidenceSelection.model_validate(
            selection_data
        )


def test_unknown_recommendation(selection_data):

    selection_data["priority_recommendation"] = (
        "I_UNKNOWN"
    )

    with pytest.raises(ValidationError):

        EvidenceSelection.model_validate(
            selection_data
        )


def test_too_many_strengths(selection_data):

    selection_data["strengths"] = [
        "E_VALID_SWAPS",
        "E_DAMAGE",
        "E_SPECIAL_ATTACKS",
        "E_TILES"
    ]

    with pytest.raises(ValidationError):

        EvidenceSelection.model_validate(
            selection_data
        )


def test_too_many_improvements(selection_data):

    selection_data["improvements"] = [
        "I_INVALID_SWAPS",
        "I_TIMEOUTS",
        "I_INVALID_SWAPS"
    ]

    with pytest.raises(ValidationError):

        EvidenceSelection.model_validate(
            selection_data
        )


def test_free_text_rejected(selection_data):

    selection_data["summary_evidence"] = (
        "You played an excellent match."
    )

    with pytest.raises(ValidationError):

        EvidenceSelection.model_validate(
            selection_data
        )


def test_extra_fields_rejected(selection_data):

    selection_data["invented_damage"] = 999

    with pytest.raises(ValidationError):

        EvidenceSelection.model_validate(
            selection_data
        )


def test_missing_field_rejected(selection_data):

    del selection_data["summary_evidence"]

    with pytest.raises(ValidationError):

        EvidenceSelection.model_validate(
            selection_data
        )


import json

from tests.evaluate_analysis import request

from services.analysis_service import (
    analysis_service,
)

from services.evidence_catalog_service import (
    evidence_catalog_service,
)

from services.selection_prompt_service import (
    selection_prompt_service,
)


def main():

    metrics = analysis_service.calculate_metrics(
        request
    )

    catalog = evidence_catalog_service.build_catalog(
        request,
        metrics
    )

    messages = selection_prompt_service.build_messages(
        catalog
    )

    print("\n=== SELECTION SYSTEM PROMPT ===\n")

    print(messages[0]["content"])

    print("\n=== SELECTION USER CONTEXT ===\n")

    print(messages[1]["content"])

    assert len(messages) == 2

    assert messages[0]["role"] == "system"

    assert messages[1]["role"] == "user"

    context = json.loads(
        messages[1]["content"].split("\n\n", 1)[1]
    )

    assert context["evidence_catalog"] == catalog

    eligible_ids = context["eligible_strength_ids"]

    assert len(eligible_ids) == 6

    assert "E_VALID_SWAPS" in eligible_ids

    assert "E_DAMAGE" in eligible_ids

    assert "E_ACCURACY" not in eligible_ids

    assert "E_MAGIC" not in eligible_ids

    print("\nSelection Prompt Evaluation PASSED.")


if __name__ == "__main__":
    main()


import json

from tests.evaluate_analysis import request

from services.analysis_service import (
    analysis_service,
)

from services.evidence_catalog_service import (
    evidence_catalog_service,
)


def main():

    metrics = analysis_service.calculate_metrics(
        request
    )

    catalog = evidence_catalog_service.build_catalog(
        request,
        metrics
    )

    print("\n=== STRUCTURED EVIDENCE CATALOG ===\n")

    print(
        json.dumps(
            catalog,
            indent=4,
            ensure_ascii=False
        )
    )

    assert catalog["result"] == "win"

    assert catalog["insufficient_evidence"] is False

    assert len(catalog["observations"]) == 8

    assert len(
        catalog["improvement_opportunities"]
    ) == 2

    assert catalog["observations"]["E_TILES"] == (
        "You matched 84 tiles."
    )

    assert catalog["observations"]["E_DAMAGE"] == (
        "You dealt 126 damage."
    )

    assert catalog["observations"]["E_ACCURACY"] == (
        "Your move accuracy was 82.61%."
    )

    assert "I_INVALID_SWAPS" in (
        catalog["improvement_opportunities"]
    )

    assert "I_TIMEOUTS" in (
        catalog["improvement_opportunities"]
    )

    print("\nEvidence Catalog Evaluation PASSED.")


if __name__ == "__main__":
    main()

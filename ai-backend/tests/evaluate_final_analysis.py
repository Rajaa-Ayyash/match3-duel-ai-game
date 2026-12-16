
import asyncio

from time import perf_counter
from statistics import mean

from models.analysis_models import (
    MatchAnalysisRequest,
)

from services.analysis_service import (
    analysis_service,
)

from services.analysis_llm_service import (
    analysis_llm_service,
)

from services.evidence_catalog_service import (
    evidence_catalog_service,
)

from services.analysis_fallback_service import (
    analysis_fallback_service,
)

from services.feedback_builder_service import (
    feedback_builder_service,
)

from tests.evaluate_analysis import request


def build_scenarios():

    scenarios = {}

    # S01 - Victory

    scenarios["S01 - Victory"] = request.model_dump()

    # S02 - Defeat

    data = request.model_dump()

    data["result"] = "loss"
    data["player"]["health"] = 0
    data["opponent"]["health"] = 35

    scenarios["S02 - Defeat"] = data

    # S03 - Draw

    data = request.model_dump()

    data["result"] = "draw"
    data["rounds_played"] = 30
    data["player"]["health"] = 40
    data["opponent"]["health"] = 40
    data["player"]["shield"] = 10
    data["opponent"]["shield"] = 10

    data["statistics"]["turns_played"] = 30
    data["statistics"]["valid_moves"] = 25

    scenarios["S03 - Draw"] = data

    # S04 - Perfect move accuracy

    data = request.model_dump()

    data["statistics"]["invalid_moves"] = 0

    scenarios["S04 - Perfect Accuracy"] = data

    # S05 - Frequent timeouts

    data = request.model_dump()

    data["statistics"]["valid_moves"] = 11
    data["statistics"]["timeouts"] = 10

    scenarios["S05 - Frequent Timeouts"] = data

    # S06 - No special attacks

    data = request.model_dump()

    data["statistics"]["special_attacks_used"] = 0
    data["statistics"]["valid_moves"] = 22

    scenarios["S06 - No Special Attacks"] = data

    # S07 - Mixed dominant elements

    data = request.model_dump()

    data["statistics"]["tiles_matched"] = {
        "fire": 25,
        "water": 12,
        "nature": 12,
        "lightning": 10,
        "magic": 25
    }

    scenarios["S07 - Mixed Elements"] = data

    # S08 - All turns timed out

    data = request.model_dump()

    data["result"] = "loss"
    data["player"]["health"] = 0

    data["player"]["shield"] = 0
    data["player"]["mana"] = 0
    data["player"]["score"] = 0

    data["opponent"]["health"] = 100

    stats = data["statistics"]

    for key in stats:

        if key == "tiles_matched":

            stats[key] = {
                element: 0
                for element in stats[key]
            }

        else:

            stats[key] = 0

    stats["turns_played"] = 24
    stats["timeouts"] = 24
    stats["damage_received"] = 100

    scenarios["S08 - All Turns Timed Out"] = data

    # S09 - Zero gameplay activity

    data = request.model_dump()

    data["result"] = "draw"
    data["rounds_played"] = 0
    data["duration_seconds"] = 0

    for player_key in ["player", "opponent"]:

        data[player_key] = {
            "health": 100,
            "shield": 0,
            "mana": 0,
            "score": 0
        }

    stats = data["statistics"]

    for key in stats:

        if key == "tiles_matched":

            stats[key] = {
                element: 0
                for element in stats[key]
            }

        else:

            stats[key] = 0

    scenarios["S09 - Zero Activity"] = data

    return scenarios


def validate_response(
    match_request,
    response
):

    metrics = analysis_service.calculate_metrics(
        match_request
    )

    assert response.result == match_request.result

    assert response.metrics == metrics

    assert response.summary.strip()

    assert response.recommendation.strip()

    assert len(response.strengths) <= 3

    assert len(
        response.areas_for_improvement
    ) <= 3

    if response.analysis_source == "fallback":

        expected = (
            analysis_fallback_service.generate_feedback(
                match_request,
                metrics
            )
        )

        assert response.summary == expected.summary

        assert response.strengths == expected.strengths

        assert (
            response.areas_for_improvement
            == expected.areas_for_improvement
        )

        assert (
            response.recommendation
            == expected.recommendation
        )

    else:

        catalog = (
            evidence_catalog_service.build_catalog(
                match_request,
                metrics
            )
        )

        observations = catalog["observations"]

        opportunities = catalog[
            "improvement_opportunities"
        ]

        result_message = (
            feedback_builder_service.RESULT_MESSAGES[
                match_request.result
            ]
        )

        expected_summaries = [
            f"{result_message} {observation}"
            for observation in observations.values()
        ]

        if not observations:

            expected_summaries = [result_message]

        assert response.summary in expected_summaries

        assert all(
            strength in observations.values()
            for strength in response.strengths
        )

        assert len(response.strengths) == len(
            set(response.strengths)
        )

        expected_improvements = {
            item["evidence"]
            for item in opportunities.values()
        }

        assert set(
            response.areas_for_improvement
        ) == expected_improvements

        assert len(
            response.areas_for_improvement
        ) == len(expected_improvements)

        if opportunities:

            first_improvement = (
                response.areas_for_improvement[0]
            )

            expected_advice = next(
                item["advice"]
                for item in opportunities.values()
                if item["evidence"] == first_improvement
            )

            assert (
                response.recommendation
                == expected_advice
            )

    stats = match_request.statistics

    if stats.invalid_moves == 0:

        assert not any(
            "invalid swap" in item.lower()
            for item in response.areas_for_improvement
        )

    if stats.timeouts == 0:

        assert not any(
            "timeout" in item.lower()
            for item in response.areas_for_improvement
        )

    if stats.special_attacks_used == 0:

        assert not any(
            "special attack" in item.lower()
            for item in response.strengths
        )

    if stats.turns_played == 0:

        assert response.analysis_source == "fallback"

        assert response.strengths == []

        assert response.areas_for_improvement == []

        assert "Insufficient gameplay" in response.summary


async def main():

    scenarios = build_scenarios()

    results = []

    print("\n=== FINAL REAL LLM EVALUATION ===\n")

    for name, data in scenarios.items():

        print("\n" + "=" * 60)
        print(name)
        print("=" * 60)

        start = perf_counter()

        source = "error"

        try:

            match_request = (
                MatchAnalysisRequest.model_validate(
                    data
                )
            )

            response = (
                await analysis_llm_service.analyze_match(
                    match_request
                )
            )

            source = response.analysis_source

            print(
                response.model_dump_json(indent=4)
            )

            validate_response(
                match_request,
                response
            )

            if name.startswith("S04"):

                assert (
                    response.metrics.move_accuracy
                    == 100.0
                )

            if name.startswith("S07"):

                assert (
                    response.metrics.dominant_element
                    == "mixed"
                )

            if name.startswith("S08"):

                assert (
                    response.metrics.timeout_rate
                    == 100.0
                )

                assert response.strengths == []

            status = "PASS"

        except Exception as exc:

            status = "FAIL"

            print(
                f"Evaluation error: "
                f"{type(exc).__name__}: {exc}"
            )

        elapsed = perf_counter() - start

        results.append({
            "scenario": name,
            "source": source,
            "status": status,
            "elapsed": elapsed
        })

        print(f"\nStatus: {status}")
        print(f"Source: {source}")
        print(f"Time: {elapsed:.2f}s")

    print("\n=== FINAL EVALUATION REPORT ===\n")

    for item in results:

        print(
            f"{item['scenario']:<30} "
            f"{item['source']:<10} "
            f"{item['status']:<6} "
            f"{item['elapsed']:.2f}s"
        )

    passed = sum(
        item["status"] == "PASS"
        for item in results
    )

    failed = len(results) - passed

    llm_results = [
        item for item in results
        if item["source"] == "llm"
        and item["status"] == "PASS"
    ]

    eligible_count = len(scenarios) - 1

    acceptance_rate = (
        len(llm_results) / eligible_count
    ) * 100

    print(f"\nTotal scenarios: {len(results)}")

    print(f"Passed: {passed}")
    print(f"Failed: {failed}")

    print(
        f"Successful LLM analyses: "
        f"{len(llm_results)}/{eligible_count}"
    )

    print(
        f"LLM acceptance rate: "
        f"{acceptance_rate:.2f}%"
    )

    if llm_results:

        average_time = mean(
            item["elapsed"]
            for item in llm_results
        )

        print(
            f"Average LLM response time: "
            f"{average_time:.2f}s"
        )

    print(
        f"Overall scenario pass rate: "
        f"{passed / len(results) * 100:.2f}%"
    )

    if failed:

        raise SystemExit(1)


if __name__ == "__main__":

    asyncio.run(main())

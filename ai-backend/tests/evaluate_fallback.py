
import asyncio
import time

from tests.evaluate_analysis import request

from services.analysis_llm_service import (
    analysis_llm_service,
)


async def main():

    print("\n=== FALLBACK INTEGRATION TEST ===\n")

    original_url = analysis_llm_service.base_url

    try:

        analysis_llm_service.base_url = (
            "http://127.0.0.1:1"
        )

        print("Simulating Ollama connection failure...\n")

        start_time = time.perf_counter()

        response = (
            await analysis_llm_service.analyze_match(
                request
            )
        )

        elapsed_time = (
            time.perf_counter() - start_time
        )

        print(response.model_dump_json(indent=4))

        assert response.analysis_source == "fallback"

        assert response.result == request.result

        assert response.metrics.total_tiles_matched == 84

        print("\nFallback integration test PASSED.")

        print(
            f"Completed in {elapsed_time:.2f} seconds."
        )

    finally:

        analysis_llm_service.base_url = original_url


if __name__ == "__main__":
    asyncio.run(main())

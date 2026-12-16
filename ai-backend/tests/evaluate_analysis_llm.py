
import asyncio
import time

from tests.evaluate_analysis import request

from services.analysis_llm_service import (
    analysis_llm_service,
)


async def main():

    print("\n=== AI POST-MATCH ANALYSIS ===\n")

    print("Analyzing match performance...\n")

    start_time = time.perf_counter()

    response = await analysis_llm_service.analyze_match(
        request
    )

    elapsed_time = time.perf_counter() - start_time

    print(response.model_dump_json(indent=4))

    print(
        f"\nAnalysis completed in "
        f"{elapsed_time:.2f} seconds."
    )


if __name__ == "__main__":
    asyncio.run(main())

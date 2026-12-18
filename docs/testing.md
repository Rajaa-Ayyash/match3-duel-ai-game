# Testing

From `ai-backend` run ` .\.venv\Scripts\python.exe -m pytest -q` (Windows PowerShell). Latest recorded result: **1562 passed, 1 warning in 6.16s**, December 18, 2026. The warning concerns Starlette TestClient/HTTPX deprecation. Mocked tests are not real-model accuracy measurements.

| Manual check | Recorded status |
|---|---|
| Level 1 complete match and analysis | Passed |
| Level 2 unlock and entry | Passed |
| Level 3 full playthrough | Not verified |
| Two-client localhost complete match | Passed |
| Multiplayer rematch | Passed |
| Actual post-match LLM analysis | Observed |
| English/Arabic calculation color labels | Observed |
| Continuous voice conversation | User confirmed working; Arabic quality limited |
| Separate-device multiplayer | Not verified |
| Clean installation on another device | Not verified |

Godot test assets include `tests/TestSuite.tscn`, `test_ai_client.gd` and `test_match_analysis_adapter.gd`. Run the test scene and inspect the script-specific checks; a fresh combined Godot test count has not been established. See [AI evaluation](ai-evaluation.md) for historical benchmarks and limitations.

Before release, repeat backend regression, full game smoke tests, voice checks, clean setup and instructor requirement review. Record failures rather than treating unchecked items as passed.

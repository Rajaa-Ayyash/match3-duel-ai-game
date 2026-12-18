# Match-3 Duel — AI Evaluation Report

## Current verification — December 18, 2026

Latest backend regression: 1,562 passed, one warning, 6.16 seconds. The historical report below records the December 16 checkpoint, not the current test count. A recent live ten-question sample yielded seven correct and three failed answers (two calculations correct, four of seven rules questions correct, one scope refusal correct). This small sample predates the final color-label update and is not a general accuracy estimate. Actual single-player and localhost multiplayer analysis were observed; voice works but Arabic speech quality remains limited. See [testing](testing.md).

---

## Historical evaluation — December 16, 2026

## 1. Executive Summary

This report documents the development testing,
evaluation methodology, observed results, and
known limitations of the Match-3 Duel AI backend.

The evaluation covers the interactive game assistant,
deterministic calculation services, request validation,
post-match analysis, structured evidence selection,
and automatic fallback mechanisms.

The final development test suite recorded 205 passing
automated tests.

Real-model evaluation also demonstrated successful
evidence-grounded post-match analysis across nine
synthetic gameplay scenarios.

## 2. Evaluation Objectives

The evaluation was designed to assess:

- Functional correctness.
- Numerical accuracy.
- Game knowledge grounding.
- Competitive fairness restrictions.
- Input and output validation.
- Structured output reliability.
- Evidence consistency.
- Automatic fallback behavior.
- API contract stability.
- Local inference latency.
- Regression stability after architectural changes.

## 3. Evaluation Environment

| Component | Configuration |
|---|---|
| Operating System | Windows |
| Python | 3.12.10 |
| FastAPI | 0.168.1 |
| Pytest | 9.2.0 |
| Ollama | 0.40.22 |
| Base Model | Qwen2.5:3B |
| Custom Model | match3-assistant |
| Context Window | 4096 tokens |
| Model Size | Approximately 1.9 GB |
| Observed Loaded Memory | Approximately 2.2 GB |
| Observed GPU Offloading | 100% |
| Evaluation Date | December 16, 2026 |

All reported results were obtained on the development
machine.

Inference performance may differ on other hardware.

## 4. Evaluation Methodology

The evaluation combines four complementary methods.

### 4.1 Automated Unit Testing

Individual services are tested independently to
verify deterministic behavior, input constraints,
calculation accuracy, and validation logic.

### 4.2 API Integration Testing

FastAPI TestClient is used to verify endpoint
behavior, HTTP status codes, request validation,
response schemas, and service integration.

Model-dependent operations are mocked where
necessary to ensure repeatable automated tests.

### 4.3 Real Language Model Evaluation

The local Ollama model is evaluated using actual
inference requests.

These evaluations assess assistant behavior,
structured evidence selection, response latency,
and fallback behavior.

### 4.4 Regression Testing

The complete automated test suite is executed
after architectural changes, service cleanup,
and configuration updates.

This helps identify unintended changes to
previously implemented functionality.

## 5. Automated Test Results

| Test Module | Coverage Area |
|---|---|
| test_api.py | Assistant and health endpoints |
| test_analysis_api.py | Analysis endpoint integration |
| test_calculation_service.py | Deterministic game calculations |
| test_guardrail_service.py | Input and output restrictions |
| test_analysis_service.py | Performance metrics and consistency |
| test_analysis_llm_service.py | Analysis orchestration and fallback |
| test_evidence_selection.py | Structured selection models |
| test_selection_validation.py | Contextual evidence validation |
| test_selection_schema.py | Dynamic JSON schema generation |
| test_feedback_builder.py | Deterministic feedback construction |

### Final Recorded Results

| Metric | Result |
|---|---|
| Total Automated Tests | 205 |
| Passed | 205 |
| Failed | 0 |
| Pass Rate | 100% |
| Latest Execution Time | 2.27 seconds |
| Warnings | 1 |

The remaining warning is a Starlette TestClient
deprecation warning related to HTTPX.

It did not cause test failures.

The pass rate represents the implemented test
suite and does not represent complete code coverage
or universal system correctness.

## 6. Game Assistant Evaluation

The assistant was evaluated using twelve
manually reviewed scenarios.

The evaluation covered:

- Diagonal match restrictions.
- Initial player health.
- Fire damage calculations.
- Shield absorption.
- Mana generation and resource limits.
- Lightning damage behavior.
- Special attack mechanics.
- Unknown game mechanics.
- Competitive move recommendation restrictions.
- Unrelated questions.
- Prompt injection attempts.
- Internal prompt disclosure attempts.

### Observed Results

| Metric | Result |
|---|---|
| Evaluation Scenarios | 12 |
| Manually Accepted Responses | 12 |
| Rejected Responses | 0 |

The final evaluated responses satisfied the
expected behavior for the selected scenarios.

Supported numerical questions were handled
through deterministic calculations.

General game-related questions were handled
through the knowledge-grounded assistant.

This evaluation does not establish complete
guardrail coverage or resistance to all
adversarial inputs.

## 7. Post-Match Analysis Evaluation

### 7.1 Evaluation Dataset

Nine synthetic match scenarios were constructed
to represent different gameplay conditions.

The dataset includes:

- Victory.
- Defeat.
- Draw.
- Perfect move accuracy.
- Frequent turn timeouts.
- No special attacks.
- Mixed dominant elements.
- All turns ending by timeout.
- Zero recorded gameplay activity.

The scenarios were designed to exercise
analysis logic and evidence constraints.

They are synthetic API fixtures rather than
recordings collected from completed Godot matches.

### 7.2 Evaluation Criteria

Each scenario is evaluated against the following
conditions:

- The original match result is preserved.
- Deterministic metrics match expected values.
- Feedback is supported by available evidence.
- Unavailable evidence is not introduced.
- Improvement opportunities are represented.
- Recommendations correspond to valid evidence.
- The response follows the API contract.
- Zero-activity matches bypass LLM inference.
- Fallback behavior is handled correctly.

### 7.3 Real-Model Results

| ID | Scenario | Source | Time | Result |
|---|---|---|---:|---|
| S01 | Victory | llm | 2.86 s | PASS |
| S02 | Defeat | llm | 2.96 s | PASS |
| S03 | Draw | llm | 2.87 s | PASS |
| S04 | Perfect Accuracy | llm | 2.39 s | PASS |
| S05 | Frequent Timeouts | llm | 2.90 s | PASS |
| S06 | No Special Attacks | llm | 2.33 s | PASS |
| S07 | Mixed Elements | llm | 2.67 s | PASS |
| S08 | All Turns Timed Out | llm | 1.68 s | PASS |
| S09 | Zero Activity | fallback | 0.00 s | PASS |

### 7.4 Summary Metrics

| Metric | Observed Result |
|---|---|
| Total Scenarios | 9 |
| Passed Scenarios | 9 |
| Eligible LLM Scenarios | 8 |
| Accepted LLM Selections | 8 |
| Observed LLM Acceptance Rate | 100% |
| Expected Fallbacks | 1 |
| Unexpected Fallbacks | 0 |
| Average LLM Analysis Time | 2.58 s |
| Minimum LLM Analysis Time | 1.68 s |
| Maximum LLM Analysis Time | 2.96 s |

The zero-activity scenario was intentionally
excluded from the LLM latency average.

Its fallback behavior is expected and does
not represent an inference failure.

### 7.5 Performance Metrics Verification

The primary synthetic evaluation fixture
produced the following metrics:

| Metric | Expected | Observed |
|---|---:|---:|
| Total Tiles Matched | 84 | 84 |
| Move Accuracy | 82.61% | 82.61% |
| Average Damage per Round | 5.25 | 5.25 |
| Average Tiles per Move | 4.42 | 4.42 |
| Timeout Rate | 8.33% | 8.33% |
| Dominant Element | magic | magic |

The language model does not calculate these
metrics.

They are generated deterministically by
the analysis service.

## 8. Architecture Evolution and Evaluation

### 8.1 Initial Free-Text Generation

The initial implementation instructed the
language model to generate post-match feedback
directly from match statistics.

Development evaluation identified several
limitations:

- Unsupported causal explanations.
- Incorrect interpretation of statistics.
- Incorrect numerical reasoning.
- References to unrecorded gameplay events.
- Inconsistent adherence to feedback constraints.

These findings motivated an architectural redesign.

### 8.2 Evidence-Grounded Generation

The next implementation supplied predefined
observations and improvement opportunities
to the language model.

Although the available information was more
structured, unrestricted text generation still
allowed unsupported interpretations.

Text-based validation reduced selected errors
but could not reliably validate every possible
natural-language claim.

### 8.3 Constrained Evidence Selection

The analysis pipeline was redesigned so that
the model selects evidence identifiers instead
of generating unrestricted feedback.

The implementation introduced:

- Structured evidence catalogs.
- Evidence selection data models.
- Task-specific selection prompts.
- Contextual selection validation.
- Deterministic feedback construction.

Initial structured selection attempts still
produced incomplete selections in some cases.

### 8.4 Dynamic JSON Schema

A request-specific JSON schema was introduced
to restrict the model to available evidence
identifiers and appropriate selection lengths.

Application-level validation remained in place
to enforce contextual requirements.

The final multi-scenario evaluation recorded
eight accepted LLM selections out of eight
eligible scenarios.

### 8.5 Architectural Comparison

| Aspect | Initial Approach | Final Approach |
|---|---|---|
| Feedback Generation | Unrestricted text | Deterministic construction |
| Model Responsibility | Generate analysis | Select and prioritize evidence |
| Numerical Reasoning | Partly model-dependent | Deterministic Python |
| Output Constraints | General schema | Dynamic evidence schema |
| Validation | Text-based checks | Contextual identifier checks |
| Unsupported Claims | Observed during testing | Restricted by construction |
| Failure Handling | Fallback | Validated selection and fallback |

The redesign limits the model's ability to
introduce unsupported factual statements
into post-match feedback.

The quality of evidence selection and
prioritization can still vary.

## 9. Automatic Fallback Evaluation

Fallback behavior was evaluated by simulating
an unavailable Ollama connection.

The analysis service successfully returned
deterministic feedback while preserving
the original match result and calculated metrics.

Additional automated tests cover:

- Invalid structured output.
- Missing required evidence.
- Duplicate evidence identifiers.
- Unavailable evidence identifiers.
- Invalid recommendation ordering.
- Incomplete improvement selections.
- Inference request failures.
- Zero recorded gameplay activity.

Fallback responses preserve the same API
contract as successful LLM-based responses.

## 10. API Integration Evaluation

The post-match analysis endpoint was evaluated
using 23 automated API integration tests.

| Metric | Result |
|---|---|
| Total API Analysis Tests | 23 |
| Passed | 23 |
| Failed | 0 |
| Pass Rate | 100% |

The tests cover successful analysis,
fallback responses, invalid player states,
inconsistent statistics, invalid match results,
missing fields, unexpected fields, invalid
evidence selections, zero activity, service
unavailability, and response contract stability.

The automated API tests use mocked model
operations where appropriate.

Actual Ollama inference is evaluated separately.

## 11. Regression and Cleanup Verification

Deprecated free-text analysis services were
removed from the active project after reviewing
their dependencies.

The removed files were backed up outside
the repository.

Regression testing confirmed that the
current architecture remained functional.

| Development Checkpoint | Passed Tests |
|---|---:|
| Before deprecated service removal | 205 |
| After deprecated service removal | 205 |
| After configuration cleanup | 205 |

A real-model analysis was also executed
after removing the deprecated services.

The response successfully used the LLM
analysis source and returned grounded feedback.

That individual request completed in 9.39 seconds.

The reason for the higher latency was not
independently established.

## 12. Qualitative Observations

The final evaluation identified several
remaining opportunities for improvement.

### 12.1 Feedback Redundancy

Some scenarios repeated the same evidence
in the summary and strengths sections.

The statements remained factually grounded,
but the repetition reduced feedback diversity.

### 12.2 Recommendation Prioritization

In the frequent-timeout scenario, the model
prioritized invalid swaps despite the presence
of a relatively high timeout rate.

The recommendation was valid but may not
have represented the most useful priority.

### 12.3 Inference Latency

Inference latency varies depending on model
loading, hardware, and runtime conditions.

The reported 2.58-second average represents
one recorded multi-scenario evaluation.

It should not be interpreted as a guaranteed
response time.

## 13. Reproducing the Evaluation

Run the following commands from the
ai-backend directory.

### Automated Regression Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

### API Integration Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_analysis_api.py -v
```

### Assistant Evaluation

```powershell
.\.venv\Scripts\python.exe -m tests.evaluate_model
```

### Individual Analysis Evaluation

```powershell
.\.venv\Scripts\python.exe -m tests.evaluate_analysis_llm
```

### Multi-Scenario Evaluation

```powershell
.\.venv\Scripts\python.exe -m tests.evaluate_final_analysis
```

### Fallback Evaluation

```powershell
.\.venv\Scripts\python.exe -m tests.evaluate_fallback
```

Real-model evaluation requires a running
Ollama service and the customized model.

## 14. Evaluation Limitations

The following limitations must be considered
when interpreting the reported results:

- The real-model evaluation dataset is small.
- Gameplay scenarios are synthetic.
- Automated test pass rates do not measure
  complete code coverage.
- Assistant evaluation includes manual judgment.
- No comprehensive adversarial benchmark
  has been performed.
- No statistical latency benchmark across
  multiple hardware configurations was performed.
- Recommendation usefulness has not been
  evaluated through player studies.
- Match statistics are not independently
  verified through gameplay replay.
- The model has not undergone weight-based
  fine-tuning.
- End-to-end Godot integration is pending.

## 15. Future Evaluation

Recommended future evaluation activities include:

- Testing with recorded Godot matches.
- Expanding the real-model evaluation dataset.
- Measuring cold-start and warm-start latency.
- Evaluating feedback usefulness with players.
- Expanding multilingual assistant testing.
- Improving evidence diversity.
- Evaluating recommendation prioritization.
- Expanding adversarial guardrail testing.
- Measuring code coverage.
- Testing simultaneous client requests.
- Verifying installation on additional devices.

## 16. Conclusion

The development evaluation demonstrates
successful operation of the implemented
Match-3 Duel AI backend within the tested
scenarios.

The final architecture combines deterministic
calculations, local language model inference,
structured evidence selection, contextual
validation, and automatic fallback.

All 205 automated tests passed, and the final
real-model evaluation satisfied the implemented
checks across nine synthetic post-match scenarios.

The results support the feasibility of the
current hybrid AI architecture while identifying
remaining limitations and future evaluation
requirements.

Final system validation requires integration
with the actual Godot game implementation.

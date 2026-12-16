
# Match-3 Duel — AI System Architecture

## 1. Introduction

The Match-3 Duel AI subsystem is a locally hosted
hybrid artificial intelligence backend designed
to provide interactive game assistance and
personalized post-match performance analysis.

The architecture combines a pretrained language
model with deterministic software components
to improve factual reliability, numerical accuracy,
maintainability, and operational resilience.

## 2. Architectural Objectives

- Provide accurate game-related assistance.
- Reduce unsupported language model claims.
- Ensure deterministic numerical calculations.
- Preserve competitive gameplay fairness.
- Generate evidence-grounded performance feedback.
- Maintain service availability through fallback.
- Avoid dependency on external AI API keys.
- Separate AI functionality from authoritative
  gameplay logic.
- Support modular development and automated testing.

## 3. High-Level Architecture

```mermaid
flowchart TD
    G[Godot Client] --> A[FastAPI Backend]
    A --> C[Game Assistant Pipeline]
    A --> P[Post-Match Analysis Pipeline]

    C --> IG[Input Guardrails]
    IG --> CR[Calculation Router]
    IG -->|Rejected request| REF[Refusal Response]
    CR -->|Supported calculation| DC[Deterministic Calculation]
    CR -->|General question| KG[Knowledge Grounding]
    KG --> PE[Prompt Engineering]
    PE --> LLM[Local Ollama LLM]
    DC --> OG[Output Guardrails]
    LLM -->|Chat answer| OG

    P --> PM[Performance Metrics]
    PM --> EC[Evidence Catalog]
    EC --> DS[Dynamic JSON Schema]
    DS --> ES[Evidence Selection Request]
    ES --> LLM
    LLM -->|Structured selection| SV[Selection Validation]
    SV -->|Valid selection| FB[Feedback Builder]
    SV -->|Invalid selection| FS[Fallback Service]
    ES -->|Inference failure| FS
    PM -->|Zero activity| FS

    REF --> R[JSON Response]
    OG --> R
    FB --> R
    FS --> R
    R --> G
```

Godot integration represents the intended client
architecture and is pending end-to-end implementation.

## 4. Architectural Layers

| Layer | Responsibility |
|---|---|
| Presentation | Godot user interfaces |
| API | HTTP endpoints and request handling |
| Validation | Pydantic schemas and consistency checks |
| Business Logic | Game calculations and performance metrics |
| Knowledge | Structured game rules and mechanics |
| AI Orchestration | Prompt construction and model communication |
| Reliability | Guardrails, evidence validation, and fallback |
| Inference | Local Qwen model through Ollama |
| Testing | Automated tests and real-model evaluations |

## 5. Local Language Model

The AI backend uses Qwen2.5:3B through Ollama.

A customized model named match3-assistant is
created using the project's Modelfile.

| Configuration | Value |
|---|---|
| Base Model | Qwen2.5:3B |
| Custom Model | match3-assistant |
| Inference Runtime | Ollama |
| Context Window | 4096 tokens |
| Deployment | Local |
| External AI API Key | Not required |

The Modelfile defines default system instructions
and inference parameters.

Individual services can override inference
parameters and supply task-specific prompts.

The model is customized through prompting,
runtime configuration, and knowledge grounding.

No weight-based fine-tuning has been performed.

## 6. Game Assistant Pipeline

### 6.1 Input Validation

Incoming requests are validated using Pydantic
and application-level guardrails.

The assistant restricts:

- Empty or excessively long questions.
- Detected prompt injection attempts.
- Detected unrelated requests.
- Prohibited competitive move recommendations.

Guardrails use rule-based detection and are
not a complete security boundary.

### 6.2 Deterministic Calculation Routing

Supported numerical questions are identified
by the calculation router.

Recognized calculations are executed using
Python rather than language model arithmetic.

The calculation service implements game
mechanics involving:

- Fire damage.
- Lightning damage.
- Shield absorption.
- Health restoration.
- Mana generation.
- Resource limits.
- Special attacks.

Not every implemented calculation is currently
exposed through natural-language routing.

Unsupported question patterns proceed to
the language model pipeline.

### 6.3 Knowledge Grounding

The game knowledge base consists of:

- knowledge/game_rules.json
- knowledge/game_mechanics.json

These files contain structured information
about the game's rules, combat mechanics,
resource limits, and victory conditions.

The knowledge service loads and caches
the JSON documents.

The prompt service combines the game
knowledge with assistant instructions.

The complete small knowledge context is
provided to the language model.

The current implementation does not use
embedding-based retrieval or a vector database.

### 6.4 Prompt Engineering

Assistant instructions define:

- The model's role.
- Permitted subject matter.
- Grounding requirements.
- Competitive fairness restrictions.
- Missing-information handling.
- Response style.

The assistant is instructed to avoid inventing
rules or mechanics that are not supported by
the supplied knowledge.

### 6.5 Language Model Inference

The Ollama service communicates with the
local inference runtime through HTTP.

The model receives system instructions,
game knowledge, and the player's question.

The service uses asynchronous HTTP requests
to avoid blocking the API event loop during
network communication.

### 6.6 Output Guardrails

Generated answers are checked using
application-level output restrictions.

Detected inappropriate or unsupported
response patterns may be replaced with
predefined refusal messages.

These checks reduce selected failure modes
but do not guarantee factual correctness
for every possible question.

## 7. Post-Match Analysis Pipeline

### 7.1 Match Data Validation

The analysis endpoint receives:

- Match result.
- Number of rounds.
- Match duration.
- Final player and opponent states.
- Recorded player statistics.
- Matched elemental tile counts.

Strict Pydantic validation rejects invalid
types, unexpected fields, missing fields,
and out-of-range values.

Additional consistency checks validate
relationships between completed actions,
player turns, and match rounds.

### 7.2 Deterministic Performance Metrics

Performance metrics are calculated by Python.

| Metric | Calculation |
|---|---|
| Total Tiles | Sum of elemental tile counts |
| Move Accuracy | Valid swaps / total swap attempts |
| Average Damage | Damage dealt / rounds played |
| Average Tiles | Matched tiles / valid swaps |
| Timeout Rate | Timeouts / player turns |
| Dominant Element | Highest elemental tile count |

Move accuracy and timeout rate are expressed
as percentages.

Undefined ratios return null.

The language model does not calculate or
modify these metrics.

### 7.3 Structured Evidence Catalog

The evidence catalog converts recorded
statistics into predefined factual observations
and improvement opportunities.

Examples:

| Identifier | Evidence Type |
|---|---|
| E_VALID_SWAPS | Successful swap statistics |
| E_ACCURACY | Calculated move accuracy |
| E_TILES | Total matched tiles |
| E_DAMAGE | Recorded damage dealt |
| E_SPECIAL_ATTACKS | Executed special attacks |
| E_HEALING | Recorded healing |
| E_SHIELD | Recorded shield generation |
| E_MAGIC | Matched Magic tiles |
| I_INVALID_SWAPS | Invalid swap attempts |
| I_TIMEOUTS | Turn timeouts |

Only observations supported by the submitted
statistics are included.

Improvement opportunities are generated when
their corresponding conditions are present.

Evidence is grounded in the submitted match
data, which is assumed to have been recorded
correctly by the game client.

### 7.4 Constrained Evidence Selection

The language model does not generate
unrestricted post-match feedback.

Instead, it selects and prioritizes identifiers
from the available evidence catalog.

The selection contains four fields:

- summary_evidence
- strengths
- improvements
- priority_recommendation

Example:

```json
{
  "summary_evidence": "E_VALID_SWAPS",
  "strengths": [
    "E_TILES",
    "E_DAMAGE",
    "E_SPECIAL_ATTACKS"
  ],
  "improvements": [
    "I_INVALID_SWAPS",
    "I_TIMEOUTS"
  ],
  "priority_recommendation": "I_INVALID_SWAPS"
}
```

This design separates AI-based evidence
prioritization from factual text generation.

### 7.5 Dynamic JSON Schema

A request-specific JSON schema is constructed
from the available evidence identifiers.

The schema restricts:

- Permitted summary identifiers.
- Eligible strength identifiers.
- Available improvement identifiers.
- Array lengths.
- Required fields.
- Nullable selections.
- Additional properties.

The schema is passed to Ollama as the
structured output format.

Schema constraints guide model generation.
Application-level validation remains necessary.

### 7.6 Contextual Selection Validation

The returned selection is validated against
the actual evidence catalog.

Validation checks include:

- Evidence availability.
- Strength eligibility.
- Duplicate identifiers.
- Required summary evidence.
- Improvement completeness.
- Recommendation availability.
- Recommendation ordering.
- Insufficient-evidence conditions.

Invalid selections are rejected before
feedback construction.

### 7.7 Deterministic Feedback Construction

The feedback builder converts validated
identifiers into predefined factual statements.

The final response contains:

- Match summary.
- Strengths.
- Areas for improvement.
- Personalized recommendation.

Numerical statements originate from the
submitted statistics and calculated metrics.

The model cannot directly insert arbitrary
free-text claims into this feedback pipeline.

### 7.8 Automatic Fallback

The fallback service generates deterministic
feedback when:

- The model is unavailable.
- An inference request fails.
- Structured output is invalid.
- Contextual validation fails.
- No player turns were recorded.

Fallback preserves the same API response
contract and deterministic performance metrics.

The analysis_source field identifies whether
feedback used successful LLM selection
or deterministic fallback.

## 8. Analysis Sequence

```mermaid
sequenceDiagram
    participant G as Godot Client
    participant A as FastAPI
    participant M as Metrics Service
    participant E as Evidence Catalog
    participant S as Selection Schema
    participant L as Ollama
    participant V as Validator
    participant F as Feedback Builder
    participant B as Fallback Service

    G->>A: Completed match statistics
    A->>M: Validate and calculate metrics
    M-->>A: Performance metrics

    alt Recorded gameplay activity
        A->>E: Build evidence catalog
        E-->>A: Available evidence
        A->>S: Build dynamic schema
        S-->>A: Structured output constraints
        A->>L: Request evidence selection

        alt Model returns a selection
            L-->>A: Structured selection
            A->>V: Validate selection

            alt Valid selection
                V-->>A: Accepted
                A->>F: Build grounded feedback
                F-->>A: Deterministic feedback
            else Invalid selection
                V-->>A: Rejected
                A->>B: Generate fallback
                B-->>A: Fallback feedback
            end

        else Inference failure
            A->>B: Generate fallback
            B-->>A: Fallback feedback
        end

    else Zero activity
        A->>B: Generate insufficient-data feedback
        B-->>A: Fallback feedback
    end

    A-->>G: Structured analysis response
```

This diagram represents the logical workflow.
The analysis orchestration service coordinates
the internal service calls.

## 9. Component Responsibilities

| Component | Responsibility |
|---|---|
| knowledge_service.py | Load and cache game knowledge |
| prompt_service.py | Construct assistant prompts |
| ollama_service.py | Orchestrate assistant inference |
| guardrail_service.py | Input and output restrictions |
| calculation_service.py | Deterministic game calculations |
| calculation_router.py | Route supported calculation questions |
| analysis_service.py | Validate statistics and calculate metrics |
| evidence_catalog_service.py | Construct factual evidence |
| selection_prompt_service.py | Build evidence selection prompts |
| selection_schema_service.py | Generate dynamic JSON schemas |
| selection_validation_service.py | Validate selected evidence |
| feedback_builder_service.py | Construct grounded feedback |
| analysis_fallback_service.py | Generate deterministic fallback |
| analysis_llm_service.py | Orchestrate post-match analysis |

## 10. Key Architectural Decisions

| Decision | Rationale |
|---|---|
| Local LLM | Avoid external AI API dependencies |
| Lightweight 3B model | Reduce local inference requirements |
| Modular services | Improve maintainability and testability |
| JSON knowledge base | Keep game rules explicit and editable |
| Deterministic calculations | Avoid relying on LLM arithmetic |
| Constrained evidence selection | Restrict unsupported analysis claims |
| Dynamic schema | Limit selection to available evidence |
| Contextual validation | Enforce evidence consistency |
| Deterministic feedback | Preserve factual grounding |
| Automatic fallback | Maintain analysis availability |
| REST API | Decouple Godot from AI implementation |

## 11. Architecture Evolution

The initial post-match analysis implementation
used unrestricted language model text generation.

Development evaluation identified issues
including unsupported performance claims,
incorrect interpretations, and invented
statistics.

The architecture was subsequently redesigned
around constrained evidence selection.

| Initial Approach | Current Approach |
|---|---|
| Free-text generation | Structured identifier selection |
| Static output schema | Request-specific dynamic schema |
| Text-based validation | Contextual identifier validation |
| LLM-generated feedback | Deterministic feedback construction |
| Greater factual uncertainty | Evidence-constrained statements |

The redesigned pipeline reduces the opportunity
for unsupported factual claims while retaining
AI-based evidence selection and prioritization.

## 12. Security and Fairness

The AI subsystem is designed to operate
independently of authoritative gameplay logic.

It does not:

- Execute player moves.
- Modify the game board.
- Determine the match winner.
- Control multiplayer synchronization.
- Require external AI credentials.

Competitive move recommendations are restricted
through assistant instructions and guardrails.

The API is intended for local development.

Authentication, public deployment security,
rate limiting, and comprehensive adversarial
testing are outside the current implementation.

## 13. Reliability and Testing

The architecture supports:

- Unit testing of deterministic services.
- Request schema validation tests.
- API integration tests.
- Evidence selection validation tests.
- Dynamic schema tests.
- Feedback construction tests.
- Automatic fallback tests.
- Real local-model evaluations.

The automated test suite recorded 205 passing
tests during development.

Real-model evaluation covered nine synthetic
post-match scenarios, including eight eligible
LLM selections and one intentional zero-activity
fallback.

All nine scenarios passed the implemented
evaluation checks.

These results represent development testing,
not a guarantee of universal correctness.

## 14. Known Limitations

- Knowledge definitions require alignment
  with the final game implementation.
- Match statistics are not independently
  reconstructed or verified through replay.
- Guardrail coverage is limited.
- Calculation routing supports selected
  natural-language patterns.
- Evidence may repeat between summary
  and strengths.
- Recommendation ordering can be improved.
- Inference latency varies by hardware
  and model loading state.
- Post-match feedback is currently English.
- The model has not undergone weight-based
  fine-tuning.
- Full Godot integration remains pending.

## 15. Conclusion

The Match-3 Duel AI backend implements a
hybrid architecture that combines local
language model inference with deterministic
software engineering techniques.

The assistant provides knowledge-grounded
game assistance, while the analysis subsystem
uses constrained evidence selection to
produce validated performance feedback.

The architecture prioritizes factual
grounding, modularity, reliability, and
maintainability while preserving a clear
separation between AI assistance and
authoritative gameplay logic.

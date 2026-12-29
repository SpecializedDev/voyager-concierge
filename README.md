# Voyager Concierge — Personal Travel & Booking Assistant (Google ADK)

A **synthetic Concierge Agent** built with **Google Agent Development Kit (ADK-Python)** for the **AI in 5 Days Assessment**.

> **Synthetic Data Notice**: All flights, boutique hotels, visa rules, and traveler records in this repository are strictly synthetic. No real customer, internal, or payment data is used.

---

## Problem & Solution

Planning a multi-constraint personal trip (matching flights, boutique hotels, visa eligibility, total budget, and recurring personal preferences) is fragmented and error-prone—and booking is a high-stakes financial action that must never execute without explicit human consent.

**Voyager Concierge** solves this with a multi-agent ADK architecture featuring strategic model routing, persistent vector preference memory, non-blocking async memory consolidation, context compaction, strict Pydantic v2 schemas, guardrails + self-eval, mandatory Human-in-the-Loop (HITL) booking confirmation, OpenTelemetry tracing, PII-scrubbed JSON logging, golden-dataset evaluations, and Terraform IaC.

---

## Architecture

```mermaid
flowchart TD
    U[Traveler] --> P["Policy plugin: redact PII, block injection"]
    P --> C["voyager_coordinator (planning model)"]
    C --> M["Preference tools: SQLite store, background saves"]
    C --> T["trip_planning_pipeline (sequential)"]
    T --> R1["flight_and_hotel_researcher (fast model)"]
    R1 --> R2["visa_and_budget_analyst (fast model)"]
    R2 --> R3["itinerary_planner (planning model)"]
    C --> B["booking_executor (planning model)"]
    B --> H{"Traveler confirms?"}
    H -- Yes --> K[Booking made]
    H -- No --> N[Nothing booked]
```

The default models are `gemini-3.8-flash` (fast) and `gemini-4-helium` (planning).

| Package | Contents |
| :--- | :--- |
| `agents/` | Agent hierarchy and ADK app |
| `tools/` | One module per tool area, plus the synthetic catalog, pricing, and guided errors |
| `schemas/` | Pydantic input and output models |
| `guardrails/` | Policy plugin, text checks, and human approval |
| `memory/` | Sessions, preference store, background saves, and compaction |
| `observability/` | JSON logs, tracing, PII redaction, and tool-call tracking |
| `config/` | Settings, model routing, and credentials |

### Design decisions

- **The model cannot approve a booking.** Approval comes only from ADK's confirmation response,
  sent by the user interface. The tool has no approval argument.
- **The model cannot set a price.** Totals are computed from the catalog.
- **The model cannot choose the user.** Preference tools take the user ID from the session.

## Quickstart

```bash
make install
make lint test evals       # offline, no API key needed

cp .env.example .env       # then add your Gemini API key
make live-smoke            # end-to-end scenario with real model calls
make run-web               # chat at http://127.0.0.1:8000
```

## Deployment

`infra/terraform` provisions Cloud Run, a runtime service account, Artifact Registry, and Secret
Manager. Build and push the `Dockerfile` image, then pass its URI as `container_image`.

## Limitations

- Prompt-injection detection matches known phrases, so it is one layer and not a full defense.
  The booking protections above do not depend on it.
- Preference search matches shared words, not meaning.
- The container stores SQLite files in `/tmp`, which Cloud Run does not keep. For durable
  sessions, set `VOYAGER_SESSION_DB_URL` to a PostgreSQL database and add its async driver.
- `evals/run_evals.py` checks tools and guardrails. Agent behavior is checked by `make live-smoke`.

## Rubric coverage

| Category | Criterion | Where |
| :--- | :--- | :--- |
| Tools | Docstrings and naming | `tools/` |
| | JSON schemas | `schemas/travel.py` |
| | Guided errors | `tools/errors.py` |
| Context and memory | System instructions | `prompts/constitution.py` |
| | History compaction | `memory/compaction.py` |
| | Persistent state | `memory/sessions.py`, `memory/preference_store.py` |
| | Async memory | `memory/async_memory.py` |
| Orchestration | Multi-agent patterns | `agents/orchestrator.py` |
| | Model routing | `config/model_router.py` |
| | Guardrails | `guardrails/policy_plugin.py`, `guardrails/checks.py` |
| | Human in the loop | `guardrails/hitl.py`, `tools/booking.py` |
| Observability | JSON logging | `observability/logging.py` |
| | Intent and outcome | `observability/intent_tracker.py` |
| | Tracing | `observability/tracing.py` |
| | PII redaction | `observability/pii_redactor.py` |
| Infrastructure | Evaluation | `evals/`, `tests/` |
| | Infrastructure as code | `infra/terraform/`, `Dockerfile` |
| | Secrets | `config/secrets.py` |

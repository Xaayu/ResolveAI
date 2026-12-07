# ResolveAI — Reliable AI-Powered Customer Support

**Building customer support that resolves issues reliably, not just generates replies.**

ResolveAI is an evolving customer support and ticket resolution system designed to help businesses handle customer queries using structured workflows, trusted data sources, controlled tool usage, and measurable reliability.

The long-term goal is to build a system that can understand customer requests, retrieve verified information, investigate order-related issues, handle supported tasks safely, and escalate cases that require human judgment.

**Status:** Prototype — the core LangGraph workflow, grounded policy responses, authenticated ticket API, and local idempotency/audit persistence are implemented. External identity issuance, agent-facing review, and transactional tools are not.

---

## Table of Contents

- [Vision](#vision)
- [The Problem](#the-problem)
- [Project Goals](#project-goals)
- [Current Implementation](#current-implementation)
- [Architecture](#architecture)
- [Example Workflow](#example-workflow)
- [Safety and Trust](#safety-and-trust)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Running Tests](#running-tests)
- [Development Roadmap](#development-roadmap)
- [Design Principles](#design-principles)
- [Limitations](#limitations)
- [Contributing](#contributing)
- [License](#license)

---

## Vision

Customer support automation should be measured by how reliably it resolves customer problems, not by how convincingly it communicates.

ResolveAI aims to move beyond conventional chatbots that provide generic answers. The long-term vision is a controlled AI system that can:

- Understand and categorize customer requests.
- Retrieve answers from approved company policies and knowledge sources.
- Access authorized business data through tools and APIs.
- Execute only explicitly supported actions under defined rules.
- Recognize uncertainty, missing information, and unsupported requests.
- Escalate sensitive or unresolved cases to human support agents.
- Track outcomes and improve through systematic evaluation.

The project is being developed incrementally. Reliability, security, and user trust take priority over adding features quickly.

## The Problem

Traditional support workflows often face several challenges:

- Repetitive questions consume support teams' time.
- Generic chatbots may provide inaccurate or unsupported answers.
- Business data is spread across order systems, knowledge bases, and support platforms.
- Automated actions can create financial, operational, or privacy risks.
- Many AI demos lack meaningful tests and evidence of reliability.

ResolveAI explores how these problems can be addressed through structured workflows, controlled data access, explicit business rules, automated testing, and eventually AI-assisted decision-making.

## Project Goals

### Primary goals

1. **Reliable answers:** Base responses on approved policies or verified business data.
2. **Controlled execution:** Restrict tools and operations to explicitly supported capabilities.
3. **Safe failure handling:** Never invent facts when information is missing or unavailable.
4. **Human escalation:** Route disputed, sensitive, or unsupported cases to a human.
5. **Measurable quality:** Evaluate behavior with test cases and progressively larger evaluation datasets.
6. **Integration readiness:** Design the core system so it can eventually connect to existing business applications.

### Initial scope

The first version uses a fictional e-commerce store and synthetic data.

| Request type | Intended behavior |
|---|---|
| Return and refund policy questions | Retrieve the relevant approved policy |
| Order-status inquiries | Retrieve order information after checking ownership |
| Delivered but missing packages | Escalate for investigation |
| Refund requests | Explain policy; do not issue refunds automatically |
| Missing information | Ask the customer for clarification |
| Unsupported operations | Decline automated execution and escalate |

Real customer data, payment operations, live order systems, and production integrations are outside the initial scope.

---

## Current Implementation

ResolveAI currently uses a LangGraph workflow with Groq-based ticket classification, deterministic fallback, and tool-backed specialist branches. It is not yet a fully AI-powered support agent.

| Component | Implementation status |
|---|---|
| Pydantic ticket input and response schemas | Implemented |
| Synthetic order database using JSON | Implemented |
| Order lookup with customer ownership check | Implemented |
| Fictional support policies stored in JSON | Implemented |
| Chunked policy retrieval using local semantic embeddings | Implemented |
| Deterministic ticket classification fallback | Implemented |
| Groq structured ticket classification | Implemented |
| Groq policy response generation grounded in retrieved sources | Implemented |
| Classification confidence and reason in graph state | Implemented |
| Order and policy specialist routing with bounded retries | Implemented |
| Integrated Python support service | Implemented |
| LangGraph workflow | Implemented |
| Automated tests with pytest | Implemented |
| Semantic retrieval and grounded RAG | Implemented |
| Escalation audit events for human follow-up | Implemented |
| Reviewer-protected human review queue and decisions | Implemented; no state-changing actions are exposed |
| FastAPI backend with JWT authentication and idempotency | Implemented |
| Local SQLite idempotency and audit persistence | Implemented |
| Web interface and support integrations | Planned |

Implementation status will change as development progresses. A feature is not considered complete merely because it appears on the roadmap.

## Architecture

The current architecture separates validation, classification, business-data access, policy retrieval, and response construction.

```text
Incoming Ticket
      |
      v
Pydantic Input Validation
      |
      v
Keyword-Based Classification
      |
      v
Python Service / Routing
      |
      +--------------------+
      |                    |
      v                    v
Order Lookup          Policy Retrieval
      |                    |
      v                    v
orders.json           policies.json
      |                    |
      +----------+---------+
                 |
                 v
        Structured Response
                 |
                 v
      Pydantic Output Validation
```

### Component responsibilities

**Schemas — `app/schemas.py`**

Defines the expected input and output structures using Pydantic. It validates field types, permitted values, and required data.

**Classifier — `app/classifier.py`**

Uses explicit keyword rules to categorize support requests. It provides a simple, deterministic baseline before introducing LLM-based classification.

**Order tools — `app/tools.py`**

Reads synthetic order records, checks whether the requested order belongs to the supplied customer ID, and returns a structured success or failure result.

**Policy retrieval — `app/retrieval.py`**

Retrieves approved policy records by topic. This is currently exact topic matching, not embedding-based or semantic retrieval.

**Support service — `app/service.py`**

Coordinates classification, tool calls, policy retrieval, escalation decisions, and structured response creation.

**Data — `data/`**

Contains synthetic order records and fictional support policies.

**Tests — `tests/`**

Contains automated checks for classification, order lookup, policy retrieval, and integrated service behavior.

---

## Example Workflow

Consider a customer asking:

> Where is my order?

The system follows these steps:

1. The request is represented by a validated `TicketInput`.
2. The classifier identifies the request as `order_status`.
3. The service checks whether an order ID was supplied.
4. The order tool searches the synthetic database.
5. The tool verifies that the order belongs to the supplied customer ID.
6. The service constructs a response using the retrieved order information.
7. Pydantic validates the structured `TicketResponse`.

If the order is missing or inaccessible, the system returns a safe error instead of inventing its status.

Example response structure:

```json
{
  "ticket_id": "T001",
  "status": "answered",
  "response": "Your order is currently shipped.",
  "category": "order_status",
  "order_id": "ORD-1001",
  "sources": ["order_database"],
  "escalation_reason": null
}
```

This example illustrates the intended response format; actual response content depends on the current implementation and stored data.

---

## Safety and Trust

Trust is a core design objective, not an optional feature.

ResolveAI follows these principles:

- **Grounded information:** Order facts come from the order data, and policy answers come from approved policy records.
- **Ownership checks:** The order tool checks customer ownership before returning order details.
- **No automatic refunds:** The current implementation cannot execute refunds or payment operations.
- **Explicit escalation:** Unsupported operations and delivery disputes can be routed to a human-support outcome.
- **Safe errors:** Missing data should produce a controlled error rather than fabricated information.
- **Validated responses:** Pydantic constrains the response structure and permitted status values.
- **Automated testing:** Expected behavior is checked before new capabilities are introduced.

These protections are foundational, not a claim of production-grade security. The ticket API requires an HS256 JWT configured with an issuer, audience, and secret of at least 32 bytes; the token subject must match the ticket's customer ID. Reviewer endpoints additionally require a trusted `roles` claim containing `support_agent`. Token issuance and key rotation are outside this prototype. SQLite stores idempotency records, audit events, cached responses, review messages, and simulated action records locally. Escalated tickets retain the original message in the review queue, but not the generated response. These records are stored unencrypted; do not use this local store for sensitive production data.

Policy embeddings are computed locally. Groq receives the customer's policy question and the retrieved policy passages to generate the grounded response. The FastEmbed model weights are downloaded on first use.

---

## Technology Stack

### Currently used

- **Python** — application logic and orchestration.
- **LangGraph** — conditional workflow routing and specialist branches.
- **FastEmbed** — local policy embeddings and semantic retrieval.
- **Groq** — structured classification and grounded policy response generation.
- **FastAPI** — HTTP API for ticket processing.
- **PyJWT** — HS256 bearer-token validation.
- **SQLite** — local idempotency records and audit events.
- **Pydantic** — input and output validation.
- **JSON** — synthetic order and policy storage.
- **pytest** — automated testing.

### Planned

- **Persistent storage** — database-backed records and workflow state.
- **Evaluation tooling** — systematic measurement of routing, factual correctness, safety, and escalation behavior.

Planned capabilities are not yet part of the working implementation.

---

## Project Structure

```text
ResolvedAI/
├── app/
│   ├── __init__.py
│   ├── schemas.py
│   ├── classifier.py
│   ├── tools.py
│   ├── retrieval.py
│   └── service.py
├── data/
│   ├── orders.json
│   └── policies.json
├── tests/
│   ├── test_tools.py
│   ├── test_retrieval.py
│   ├── test_routing.py
│   └── test_service.py
├── requirements.txt
├── .gitignore
└── README.md
```

The tree describes the intended structure at this development stage. Keep only files that actually exist in the repository, and update the tree when the implementation changes.

---

## Getting Started

### Prerequisites

- Python 3.11 or later, with a compatible environment.
- pip.
- Git (optional, but recommended for version control).

### 1. Clone the repository

Replace the placeholder with the actual repository URL after publishing it.

```bash
git clone <repository-url>
cd ResolvedAI
```

Alternatively, open your existing local project directory in VS Code.

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, use the appropriate activation method for your terminal rather than changing system-wide security settings unnecessarily.

### 3. Install dependencies

Install the dependencies listed in `requirements.txt`.

If that file is not yet populated, install the currently used packages:

```bash
python -m pip install pydantic pytest
```

### 4. Run the tests

From the project root:

```bash
python -m pytest tests/ -v
```

The tests use synthetic local data and do not require a live LLM API or external service.

### 5. Run the API

Configure authentication before starting the API. Generate a strong secret (at least 32 bytes) and provide the same secret, issuer, and audience to the trusted token issuer:

```powershell
$env:AUTH_JWT_SECRET = "<strong-secret-of-at-least-32-bytes>"
$env:AUTH_JWT_ISSUER = "resolveai"
$env:AUTH_JWT_AUDIENCE = "resolveai-api"
```

The same settings can be placed in a local `.env` file. Copy `.env.example`
to `.env`, set a unique secret of at least 32 bytes, and restart the API after
changing authentication settings. Do not commit `.env` or real signing secrets.

The SQLite database defaults to `~/.resolveai/state.sqlite3`. Set `RESOLVEAI_STATE_DB` to choose another path. The `/tickets` endpoint requires a customer Bearer JWT and an `Idempotency-Key` header; `/health` is public. Agents with a `support_agent` role can inspect `GET /reviews` and submit `POST /reviews/{review_id}/decision` with `{"decision":"resolved"}` or `{"decision":"dismissed"}`. Customers can request a simulated refund or cancellation through `POST /actions`; each request is queued until a support agent approves or rejects it through `POST /actions/{action_id}/decision`. Customers can check their own action status with `GET /actions/{action_id}`. An approval records a simulation only: no money moves and no order data is modified.

From the project root, start the development server with:

```bash
python -m uvicorn App.api:app --reload
```

Running from the project root puts `App` on Python's import path. Do not run
`App\api.py` directly; the application uses package imports rooted at the
project directory.

---

## Development Roadmap

The roadmap is intentionally incremental. Each stage should establish working behavior and measurable tests before the next stage is introduced.

### Phase 1 — Reliability and evaluation

- Define ticket and response schemas.
- Create synthetic order and policy datasets.
- Implement order lookup and customer ownership checks.
- Implement policy retrieval.
- Validate the API, deterministic routing, tool failures, and security boundaries.
- Establish baseline evaluations.

**Status:** Complete.

### Phase 2 — Groq LLM integration and classification confidence

- Classify tickets with Groq structured output.
- Fall back to deterministic classification when the LLM fails.
- Preserve `needs_clarification` and the classification reason in graph state.
- Route uncertain tickets to clarification instead of specialist handling.
- Test live classification examples and graph-level fallback behavior.

**Status:** Complete.

### Phase 3 — Specialist workflow and bounded retries

- Give order and policy specialists distinct tool-backed responsibilities.
- Route requests to the appropriate specialist through controlled graph edges.
- Retry transient specialist failures at most once.
- Return safe errors when retries are exhausted.
- Test specialist recovery and repeated failure behavior.

**Status:** Implemented; checkpointing remains unnecessary until workflows need persistence.

### Phase 4 — Grounded RAG

- Chunk approved policy documents and retrieve relevant evidence using local embeddings.
- Generate concise policy answers through Groq using only retrieved evidence.
- Validate all cited policy IDs against retrieved sources.
- Abstain safely when evidence is missing, conflicting, or uncited.
- Test semantic matches, chunk retrieval, unsupported questions, and invalid citations.

**Status:** Implemented; retrieval and generation quality should continue to be evaluated as the approved policy collection grows.

### Phase 5 — Controlled tools and human review

- Separate information retrieval from actions that change business state.
- Require authenticated access to the ticket API and bind ticket identity to the JWT subject.
- Persist idempotency reservations, replay completed responses, and reject conflicting key reuse.
- Record audit events, including cases requiring human review; processing failures release reservations for safe retry.
- Provide reviewers with a protected queue of escalated tickets; retain the customer message for investigation and exclude the generated response.
- Accept refund requests only for delivered orders within the 30-day return window; accept cancellation requests only for processing orders.
- Require reviewer approval for both action types, reject repeat decisions, and record a simulation in the SQLite action ledger.
- Do not connect simulated approvals to payment or order systems; no real business action is executed.
- Continue testing prompt-injection attempts and malicious customer input as tool capabilities are introduced.

**Status:** Core API controls, local audit/idempotency persistence, a reviewer-protected escalation queue, and approval-gated refund/cancellation simulations are implemented. Integration with real order or payment tools remains pending.

### Phase 6 — API and integration

- Provide a same-origin web support console for customers and support agents.
- Connect an external identity provider and establish production key management.
- Connect a frontend or support platform.
- Replace prototype-local SQLite with production persistence and tenant isolation before serving multiple businesses.
- Deploy only after security and reliability requirements are met.

**Status:** A same-origin customer and support-agent web console is implemented against the existing API. External identity-provider integration, production persistence, tenant isolation, and deployment remain planned.

## Evaluation Strategy

ResolveAI aims to measure behavior rather than rely on demonstrations alone.

Important evaluation dimensions include:

| Metric | What it measures |
|---|---|
| Routing accuracy | Whether tickets reach the appropriate workflow |
| Factual correctness | Whether order and policy information is correct |
| Source grounding | Whether policy answers are supported by approved sources |
| Authorization correctness | Whether protected order information remains inaccessible |
| Escalation recall | Whether cases requiring human intervention are escalated |
| Unsupported-action rate | Whether the system attempts prohibited operations |
| Tool failure handling | Whether failures produce safe, controlled outcomes |
| Latency and cost | Whether the workflow is practical to operate |

Small test suites are useful for regression testing but are not sufficient to establish production reliability. Meaningful claims require larger, representative evaluation datasets, including cases not used during development.

---

## Limitations

The current version has important limitations:

- Deterministic fallback classification depends on keyword rules and may miss alternative phrasing.
- The local semantic index is built from the small synthetic policy collection; retrieval quality needs broader evaluation.
- Order and policy records are local synthetic JSON data.
- JWT authentication is locally validated with a configured shared HMAC secret; token issuance, key rotation, and external identity-provider integration are not implemented.
- Idempotency response cache data is stored as plaintext in the local SQLite database.
- Groq receives policy queries and retrieved policy passages for response generation.
- Specialist retry budgets are in-memory for a single request; workflows are not persisted.
- Human review is available through the API, but does not create an external support ticket or notify an agent.
- The review queue stores escalated customer messages in plaintext in local SQLite.
- Refund and cancellation approvals only write a simulation result to SQLite; order JSON and payment systems are not changed.
- Production-grade monitoring, persistence, rate limiting, and tenant isolation remain future work.

ResolveAI should currently be treated as an educational and experimental prototype, not a production customer-support service.

---

## Design Principles

**Trust before complexity.** Build reliable behavior before expanding the feature set.

**Evidence before answers.** Use trusted sources for business facts.

**Authorization before access.** A record's existence does not imply permission to view it.

**Escalation before unsafe automation.** Human review is preferable to an unsupported or irreversible action.

**Tests before expansion.** New capabilities should be accompanied by tests and measurable acceptance criteria.

**Specialization only when justified.** Use the simplest architecture that meets the reliability requirements.

---

## Contributing

Contributions and technical feedback are welcome.

Useful contributions include:

- Additional synthetic test cases.
- Better classification and policy retrieval strategies.
- Security and authorization improvements.
- Failure-handling tests.
- Evaluation datasets and reproducible benchmarks.
- Documentation and architecture improvements.

Before proposing major architectural changes, explain the problem they solve and how the improvement can be measured.

## License

No license has been selected yet. Until a license is added to the repository, do not assume that the project is available for unrestricted reuse, redistribution, or commercial use.

---

**ResolveAI is being built incrementally, with one objective: make customer-support automation more reliable, controlled, and worthy of user trust.**

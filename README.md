# ResolveAI — Reliable AI-Powered Customer Support

**Building customer support that resolves issues reliably, not just generates replies.**

ResolveAI is an evolving customer support and ticket resolution system designed to help businesses handle customer queries using structured workflows, trusted data sources, controlled tool usage, and measurable reliability.

The long-term goal is to build a system that can understand customer requests, retrieve verified information, investigate order-related issues, handle supported tasks safely, and escalate cases that require human judgment.

**Status:** Early development — foundational Python workflow implemented; LangGraph integration and AI-powered capabilities are planned.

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
| Human approval workflow | Planned |
| FastAPI backend | Implemented |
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

These protections are foundational, not a claim of production-grade security. The current customer ID is supplied to the service and is not verified through an authentication provider. Production deployment will require authenticated identity, stronger authorization, audit logging, and additional security controls.

Policy embeddings are computed locally. Groq receives the customer's policy question and the retrieved policy passages to generate the grounded response. The FastEmbed model weights are downloaded on first use.

---

## Technology Stack

### Currently used

- **Python** — application logic and orchestration.
- **LangGraph** — conditional workflow routing and specialist branches.
- **FastEmbed** — local policy embeddings and semantic retrieval.
- **Groq** — structured classification and grounded policy response generation.
- **FastAPI** — HTTP API for ticket processing.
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
- Add authenticated access to relevant tools.
- Require explicit authorization and human approval for sensitive operations.
- Implement idempotency, audit trails, and safe retries where appropriate.
- Test prompt-injection attempts and malicious customer input.

### Phase 6 — API and integration

- Expose the core workflow through FastAPI.
- Add request validation, authentication, and error handling.
- Connect a frontend or support platform.
- Add persistence and tenant isolation before serving multiple businesses.
- Deploy only after security and reliability requirements are met.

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
- Customer identity is not authenticated by the application.
- Groq receives policy queries and retrieved policy passages for response generation.
- Specialist retry budgets are in-memory for a single request; workflows are not persisted.
- Human escalation does not currently create a real support ticket or notify an agent.
- No real refunds, cancellations, or other transactional operations are supported.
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

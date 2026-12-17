# Autonomous 3D Navigation AI Agent

An LLM-orchestrated 3D route-planning agent for a point drone moving through a bounded environment containing axis-aligned box obstacles. The LLM interprets the request and chooses navigation tools; deterministic Python code generates, validates, measures, ranks, and serializes routes.

> **Offline-first:** use `LLM_PROVIDER=mock` to run the public cases and all tests without an API key. For actual LLM tool selection, configure an OpenAI-compatible provider or Ollama.

## Features

- Loads arbitrary scenes from JSON (`bounds`, `start`, `goal`, altitude/distance/clearance limits, obstacles and preference).
- Visibility-graph route planning with Dijkstra shortest-path search and alternative edge-blocking attempts.
- Segment-level validation, including obstacle clearance, bounds, altitude and total path length.
- Independent validation of generated candidates before a route can be recommended.
- Up to three distinct routes, ranked by shortest distance or greatest minimum clearance.
- LLM tool calling with OpenAI-compatible endpoints and local Ollama support; deterministic mock provider for offline runs.
- Persistent session state, bounded planning/tool retries, JSON event logs and schema-validated output.
- Automated tests for geometry, planning, validation, feasibility, provider configuration, tool execution and result writing.

## Requirements

- Python 3.10 or newer
- Packages in `requirements.txt`

## Setup (Windows PowerShell)

```powershell
cd autonomous-3d-navigation
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

The checked-in `.env.example` defaults to the offline mock provider. No API key is needed for the mock provider.

### Configure a real LLM

Edit `.env` and choose one provider:

**OpenAI or another OpenAI-compatible endpoint**
```dotenv
LLM_PROVIDER=openai
LLM_MODEL=gpt-4o-mini
LLM_API_KEY=your_api_key
LLM_BASE_URL=
```

For a compatible service, set `LLM_BASE_URL` to its `/v1` endpoint. Keep credentials only in your local `.env`; never commit or submit that file.

**Ollama**
```dotenv
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=qwen2.5:7b
```

Start Ollama and pull the selected model before running. The model must support OpenAI-compatible tool/function calling.

**Offline mock**
```dotenv
LLM_PROVIDER=mock
MOCK_MODEL=mock-navigation-agent
```

The mock provider is a deterministic test/demo stub. It is not a substitute for a live language model when evaluating natural-language interpretation or autonomous tool choice.

## Run

General interface:

```powershell
python run.py --scene datasets/case_a.json --request "Find three routes and recommend the shortest." --out results/my_result.json
```

Optional `--session session.json` retains scene constraints and history between calls:

```powershell
python run.py --scene datasets/case_a.json --request "Find three routes and recommend the shortest." --out results/result_A.json --session session.json

python run.py --scene datasets/case_a.json --request "Use case B obstacles and limit altitude to 4 m." --out results/result_B.json --session session.json

python run.py --scene datasets/case_a.json --request "Now find the route with the greatest clearance among the feasible routes." --out results/result_B_clearance.json --session session.json

python run.py --scene datasets/case_c.json --request "Find a route from start to goal." --out results/result_C.json
```

The second command resolves `case B` to `datasets/case_b.json` and changes the obstacle set and altitude while retaining the other session constraints. The third command continues that same session and changes only the ranking preference.

Each invocation writes a result JSON that is checked against `schema/result.schema.json`. `ok`, `partial`, `infeasible`, `not_found` and `error` are result statuses; a successfully written result is a completed command even when no route exists.

## Tests

Run the complete offline test suite:

```powershell
python -m pytest -v
```

The suite uses a stubbed LLM and does not require API credentials or network access. It covers successful tool use, invalid routes, infeasibility proofs, malformed tool arguments, simulated failures, provider configuration, schema validation and geometry.

## Architecture

```mermaid
flowchart TD
    U[User request + scene JSON] --> R[run.py]
    R --> S[Session manager]
    S --> A[NavigationAgent]
    A --> L[Configured LLM provider]
    L -->|tool selection| T[Navigation tools]
    T --> P[Visibility-graph planner]
    P --> V[Segment-level route validator]
    V --> T
    T -->|candidate routes| A
    A --> IV[Independent Python validation]
    IV --> RB[Result builder + ranking]
    RB --> RW[JSON schema validation + writer]
    RW --> O[results/*.json]
    A --> EL[Event logger]
    P --> EL
    IV --> EL
    RB --> EL
```

### Main modules

| Path | Responsibility |
|---|---|
| `run.py` | CLI, scene resolution, orchestration and output |
| `models/scene.py`, `models/loader.py` | Typed scene models and JSON loading |
| `navigation/geometry.py` | 3D distances and segment/box geometry |
| `navigation/planner.py` | Candidate generation, visibility graph, Dijkstra and alternatives |
| `navigation/validator.py` | Full-path validation against all constraints |
| `navigation/feasibility.py` | Conservative proofs of infeasibility |
| `navigation/route_selection.py` | Route distinctness and deterministic ranking |
| `agent/llm_agent.py` | LLM loop, tool selection, independent validation and retries |
| `agent/provider.py`, `agent/config.py` | Provider selection and configuration |
| `agent/session_manager.py` | Persistent scene constraints and request history |
| `agent/result_builder.py`, `agent/result_writer.py` | Status assignment and schema-validated JSON |
| `agent/event_logger.py` | JSON Lines event logging |
| `tools/` | Tool interfaces and input schemas |
| `tests/` | Offline automated tests |

## Output contract

Every result contains:
- `scene_id`, original `request`, `status` and `attempt_count`;
- `routes`: only independently validated routes, with waypoints, length and minimum clearance;
- `rejected_routes`: candidates rejected during independent validation;
- `recommendation`: the top-ranked route and a metric-based explanation, or `null`;
- `shortfall`: why fewer than three routes were found, or why infeasibility was proven;
- `error`: structured failure information, or `null`.

All coordinates and distances are metres. Bounds are inclusive. The drone is modelled as a point. Routes are straight segments between waypoints and are limited to 30 waypoints. Clearance is Euclidean distance from the route to each obstacle box. Segment checks use a 1e-6 m tolerance. Route metrics are reported to three decimal places. Distinctness uses samples spaced at approximately 0.02 m and the 1.5 m separation rule. Ranking uses the 0.001 m primary-metric tie tolerance, then the secondary metric, waypoint count and lexicographic waypoint order.

## Public cases

| Case | Altitude cap | Obstacles | Expected outcome |
|---|---:|---|---|
| A | 9 m | O1: `(4,3,0)`–`(6,7,5)` | Multiple distinct feasible routes |
| B | 4 m | O1: `(4,3,0)`–`(6,7,5)`; O2: `(4,0,0)`–`(6,2,9)` | Replan within lower altitude |
| C | 9 m | Wall: `(4,0,0)`–`(6,10,10)` | Infeasible proof |

Common start `(1,5,2)`, goal `(9,5,2)`, bounds `(0,0,0)`–`(10,10,10)`, maximum distance `30 m`, minimum clearance `0.5 m`.

## Assumptions and limitations

- The drone is a point; no vehicle radius, dynamics, acceleration, wind, energy, sensor uncertainty or real-world flight rules are modelled.
- Obstacles are static, axis-aligned boxes.
- The visibility graph is built from a finite set of generated candidate points. A missing route is not automatically proof of infeasibility; the system reports `not_found` unless the feasibility module can justify a proof.
- The mock provider deterministically requests the route-generation tool and is intended for offline testing. Use OpenAI/Ollama to exercise actual LLM interpretation and tool selection.
- Ollama compatibility depends on the selected model's tool-calling support.

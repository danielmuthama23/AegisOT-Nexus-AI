# AegisOT Nexus AI

**Real OT cybersecurity investigation software around a safely isolated synthetic process.**

AegisOT Nexus AI is a functional industrial-cyber defense platform that combines live telemetry ingestion, deterministic anomaly detection, evidence-backed AI investigation, lexical RAG, persistent incident records, audit logging, MCP tooling, and a React command center. The included water-treatment plant is a controlled digital twin; it is not a claim that the system already monitors or protects real plant equipment.

The project turns OT security engineering workflows into executable software:

- continuously stores time-series telemetry and operational state;
- evaluates deterministic process-safety and cyber-anomaly rules;
- correlates assets, alerts, process state, and technical documents;
- produces an auditable six-agent investigation trace;
- retains incidents and administrative actions in PostgreSQL;
- exposes read-only operational tools through MCP;
- supports grounded fallback or optional local/cloud LLM providers;
- provides a web interface for operations, investigation, and knowledge management.

## Architecture

```text
React / Vite Command Center
            |
            | REST / JSON
            v
FastAPI API + investigation workflow
            |
    +-------+-------+----------------+
    |               |                |
PostgreSQL      Lexical RAG       LLM provider
telemetry,      PostgreSQL       grounded fallback,
assets, alerts, document store   Ollama, or OpenAI
incidents, audit

Digital twin process state
            |
            v
2-second telemetry loop + rule engine
```

Docker Compose provides PostgreSQL, Qdrant, the API, the MCP server, and the frontend. Qdrant is currently included as infrastructure but the default document retrieval implementation searches PostgreSQL document chunks lexically. MCP operations use read-only HTTP API calls, except the explicitly allowlisted scenario tool that can change only the isolated in-memory digital twin.

## Security and safety model

This repository does **not** connect to real PLCs and does not expose unrestricted industrial control actions. The `sensor_spoofing`, `dosing_anomaly`, and `reset` operations affect only the local synthetic plant object.

There is no production write path for:

- PLC registers or tags;
- controllers or remote terminal units;
- pumps, valves, dosing systems, or safety instrumented systems;
- network scanning or exploitation;
- shell execution;
- arbitrary HTTP or file commands through MCP.

Do not use this project as the basis for a real operational decision without independent engineering validation and approved safety controls.

## Core capabilities

### Continuous telemetry

The API updates the synthetic water-treatment state at the configured interval. Telemetry includes:

- water tower level;
- pump state;
- float indication;
- dosing duration;
- chemical concentration index;
- scenario and process state;
- UTC timestamps and asset identifiers.

Data is retained in PostgreSQL and available through live and history endpoints.

### Deterministic detection

The detection engine uses explicit, explainable rules rather than a hidden model:

| Detection | Condition | Severity |
|---|---|---|
| Water tower overfill risk | Level at or above 95% while the pump is running | Critical |
| Water-level sensor inconsistency | Level at or above 80% while the float reports NORMAL | High |
| Abnormal chemical dosing duration | Dosing duration above 10 seconds; baseline is 2 seconds | Critical |
| Chemical concentration anomaly | Relative concentration above 1.0 | High |

A rule-based risk score is calculated from the same process state and ranges from 0 to 100. An alert is an anomaly indicator, not proof of malicious activity.

### Hybrid AI investigations

An investigation is performed through a sequential evidence workflow:

1. **Sentinel** reviews active detections.
2. **Atlas** identifies affected assets and context.
3. **Sherlock** correlates alerts with asset evidence.
4. **Oracle** calculates current operational risk.
5. **Athena** retrieves relevant technical knowledge.
6. **Guardian** provides a defensive response plan.

The complete agent trace, model provider, citations, risk score, and generated answer are stored as an incident. LLM output is advisory and the system instructs models to distinguish facts from hypotheses and never claim malicious activity without evidence.

Three provider modes are supported:

- `none`: built-in grounded fallback, requiring no external model;
- `ollama`: local Ollama generation;
- `openai`: OpenAI chat-completions generation using an API key.

If an external provider fails, the platform falls back to the grounded deterministic response.

### Knowledge retrieval

The knowledge subsystem can ingest PDF, TXT, MD, CSV, and LOG files up to 8 MB. Documents are chunked with overlap and stored in PostgreSQL. Queries use normalized term overlap to rank chunks and do not require an embedding service for normal operation.

Seeded documents cover Modbus limitations, water-treatment safety, OT incident response, and ICS threat intelligence. Uploaded documents become evidence sources for investigations and are returned with citations.

### MCP integration

The stdio MCP server provides:

- asset inventory retrieval;
- live telemetry retrieval;
- security alert retrieval;
- incident retrieval;
- lexical knowledge search;
- a restricted allowlisted digital-twin scenario action.

The scenario action accepts only `sensor_spoofing`, `dosing_anomaly`, and `reset`, and is explicitly limited to the synthetic process.

### React command center

The frontend provides:

- security posture and process overview;
- OT asset inventory;
- active alerts and evidence;
- AI investigation chat and agent trace;
- water-treatment telemetry chart;
- digital-twin scenario controls;
- document upload and knowledge index management.

## Technology stack

- Backend: Python, FastAPI, SQLAlchemy, Pydantic Settings
- Data: PostgreSQL 16; optional Qdrant deployment
- AI: Ollama or OpenAI-compatible request flow, deterministic fallback
- Retrieval: lexical PostgreSQL document search
- MCP: Python FastMCP server
- Frontend: React 18, TypeScript, Vite, Recharts, Lucide
- Deployment: Docker Compose

## Quick start

1. Create the environment file:

```bash
cp .env.example .env
```

2. Build and start the stack:

```bash
docker compose up --build -d
```

3. Open:

- Command center: http://localhost:5173
- API and Swagger UI: http://localhost:8000/docs
- API health: http://localhost:8000/health
- Qdrant dashboard: http://localhost:6333/dashboard

Docker build and package downloads require network access. On systems where Docker socket access is restricted, grant the Docker group or prefix Docker commands with `sudo`:

```bash
sudo usermod -aG docker "$USER"
newgrp docker
docker compose up --build -d
```

## Local development

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

PostgreSQL must be available through `DATABASE_URL` before starting the API.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend uses `VITE_API_URL`, defaulting to `http://localhost:8000`.

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL SQLAlchemy connection URL | Compose database URL |
| `CORS_ORIGINS` | Allowed frontend origins | `http://localhost:5173` |
| `SIMULATION_INTERVAL_SECONDS` | Telemetry generation interval | `2` |
| `LLM_PROVIDER` | `none`, `ollama`, or `openai` | `none` |
| `OLLAMA_BASE_URL` | Ollama API base URL | `http://host.docker.internal:11434` |
| `OLLAMA_MODEL` | Ollama model name | `llama3.2` |
| `OPENAI_API_KEY` | OpenAI API key | Empty |
| `OPENAI_MODEL` | OpenAI model name | `gpt-4o-mini` |
| `QDRANT_URL` | Optional Qdrant service URL | `http://qdrant:6333` |
| `AEGISOT_API_URL` | API base URL used by MCP | `http://api:8000` |

No API key is required for default operation.

## REST API

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Service health |
| `GET` | `/api/v1/overview` | Plant state, asset counts, alerts, and risk |
| `GET` | `/api/v1/assets` | Asset inventory |
| `GET` | `/api/v1/telemetry/live` | Current state and recent telemetry |
| `GET` | `/api/v1/telemetry/history?limit=100` | Telemetry history, maximum 1000 rows |
| `GET` | `/api/v1/alerts` | Most recent alerts |
| `GET` | `/api/v1/incidents` | Recorded AI investigations |
| `GET` | `/api/v1/audit` | Administrative and investigation audit log |
| `POST` | `/api/v1/simulation/scenario` | Apply an allowlisted digital-twin scenario |
| `POST` | `/api/v1/ai/investigate` | Run the AI investigation workflow |
| `POST` | `/api/v1/knowledge/ingest` | Ingest a PDF, TXT, MD, CSV, or LOG document |
| `POST` | `/api/v1/knowledge/query` | Search indexed knowledge |
| `GET` | `/api/v1/knowledge/documents` | List indexed documents |

Example scenario request:

```bash
curl -X POST http://localhost:8000/api/v1/simulation/scenario \
  -H 'Content-Type: application/json' \
  -d '{"scenario":"sensor_spoofing"}'
```

Example investigation request:

```bash
curl -X POST http://localhost:8000/api/v1/ai/investigate \
  -H 'Content-Type: application/json' \
  -d '{"question":"Why is the tower level rising?"}'
```

## MCP

The MCP server communicates over stdio and calls the FastAPI service. Example entry point:

```bash
cd mcp-server
python server.py
```

Its tools are designed for read-only defense workflows. Only `simulate_scenario` changes state, and it is restricted to the in-memory digital twin.

## Validation

The repository includes backend pytest coverage for detection behavior. Run it with:

```bash
cd backend
pytest
```

You can also validate Docker services with:

```bash
docker compose ps
docker compose logs --tail=100
curl http://localhost:8000/health
```

## Current implementation boundaries

AegisOT is a deployable research and demonstration platform, not a safety-certified OT monitoring product. The following are not claimed or implemented:

- direct PLC, DCS, RTU, or SCADA connectivity;
- passive packet capture or protocol decoding;
- Modbus polling or native register access;
- SIEM/SOAR integrations;
- authentication or role-based access control by default;
- cryptographic evidence signing;
- production-grade vector retrieval or hybrid search;
- certified risk scoring or safety interlocks;
- automated containment or control-system writes;
- adversary attribution or threat confirmation;
- high availability or horizontal scaling configuration.

A real deployment would require authenticated APIs, per-role authorization, secure network segmentation, asset discovery adapters, protocol collectors, message brokers or streaming storage, signed audit trails, retention controls, and integration through an OT-approved change and safety process.

## Interface screenshots

The following screenshots show the working React command center from the implemented application.

### AI Investigation

![AI Investigation screenshot](screenshots/Screenshot%202026-12-01%20at%2000-53-57%20AegisOT%20Nexus%20AI.png)

The AI Investigation view accepts a defensive security question and runs the complete evidence-based investigation workflow. The example question asks why the water tower is behaving abnormally. The output identifies the process state and active detections in the captured snapshot and explicitly notes that observations do not prove malicious activity.

The page presents the six coordinated stages:

- **Sentinel:** reviews active detections.
- **Atlas:** correlates affected asset context.
- **Sherlock:** groups and examines the evidence.
- **Oracle:** calculates the operational risk result.
- **Athena:** retrieves relevant OT knowledge.
- **Guardian:** proposes defensive next steps.

The result also lists retrieved source documents with citations, allowing operators to inspect the knowledge used by the investigation.

### Overview

![Overview screenshot](screenshots/Screenshot%202026-12-01%20at%2000-54-28%20AegisOT%20Nexus%20AI.png)

The Overview dashboard provides a live summary of the water-treatment security posture. In the captured snapshot, it reports six registered OT assets, two open alerts, a water level of approximately 69.08%, and a rule-based risk index of 8/100. The process state is normal.

The water-level telemetry chart shows the synthetic process signal changing over time. The process panel visualizes the current tank level and reports that the pump is normal and the float is normal. Recent security alerts and scenario controls are also displayed for situational awareness and isolated testing.

### OT Assets

![OT Assets screenshot](screenshots/Screenshot%202026-12-01%20at%2000-54-57%20AegisOT%20Nexus%20AI.png)

The OT Assets view shows the registered industrial inventory. It includes a water tower PLC, chemical dosing PLC, water-level sensor, chemical concentration sensor, pump, and operator HMI. Each row identifies the asset type, zone, protocol or interface, criticality score, and online status.

The inventory is stored in PostgreSQL and rendered from the live `/api/v1/assets` endpoint. This is an asset registry for the isolated demonstration environment, not an inventory produced by live discovery or network scanning.

### Knowledge Center

![Knowledge Center screenshot](screenshots/Screenshot%202026-12-01%20at%2000-55-08%20AegisOT%20Nexus%20AI.png)

The Knowledge Center supports document ingestion and evidence retrieval. The interface provides a document upload control and a list of indexed documents.

The displayed index includes the seeded OT security sources for Modbus, water treatment, incident response, and ICS threat intelligence. Operators can upload PDF, TXT, MD, CSV, or LOG documents up to 8 MB. Uploaded and seeded content becomes available to the Athena retrieval stage and the knowledge query API.

### Digital Twin

![Digital Twin screenshot](screenshots/Screenshot%202026-12-01%20at%2000-55-26%20AegisOT%20Nexus%20AI.png)

The Digital Twin view provides a visual representation of the isolated water-treatment process. The screenshot shows the tank at approximately 64.81%, with the pump in the normal state and the float in the normal state.

The Scenario Laboratory offers three allowlisted controls:

- sensor discrepancy testing;
- chemical dosing anomaly testing;
- restoration of the normal baseline.

These controls demonstrate detection and investigation behavior without sending a command to a real pump, PLC, valve, or process-safety system.

## Safety and responsible use

The included model is educational and synthetic. It must not be connected to real infrastructure or used to operate process equipment. Validate all operational decisions with qualified OT and safety engineers. AI-generated findings are advisory, and no AI tool has unrestricted PLC write access.

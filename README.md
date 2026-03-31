# AI MeetingOps Agent

Full-stack implementation of AI MeetingOps agent with non-linear orchestration, RAG retrieval, MCP tool server, session state, observability and cloud-ready deployment.

## Stack

- Backend: Python 3.11 + FastAPI
- Flow orchestration: LangGraph
- Agent analysis pipeline: LangChain
- Frontend: React + TypeScript + Vite
- Session state: Redis
- History/audit persistence: PostgreSQL
- Vector store target: Qdrant (service included), in-memory KB adapter for local default
- Observability: Prometheus + Grafana

## Repository Structure

- `backend/app` - API, orchestration, domain, infra adapters, MCP server, tests
- `backend/Dockerfile.api` - FastAPI image
- `backend/Dockerfile.mcp` - FastMCP image
- `frontend/src` - UI pages, components, polling hooks, API client
- `deploy/prometheus` - Prometheus scrape config
- `docker-compose.yml` - Local multi-service environment

## Local Development

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
uvicorn app.main:app --reload --port 8000
```

Run MCP server separately:

```bash
cd backend
source .venv/bin/activate
uvicorn app.mcp_main:app --reload --port 8101
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Docker Compose

```bash
docker compose up --build
```

`api` и `mcp` запускаются как два независимых сервера в разных контейнерах.

Services:

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000/api`
- MCP server (FastMCP): `http://localhost:8101/mcp`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3000`

## LLM Configuration (ENV)

LLM-анализ управляется через переменные окружения backend API:

- `LLM_ENABLED` - включить внешний LLM (`true/false`)
- `LLM_PROVIDER` - поддерживается `openai` / `openai_compatible` / `grok`
- `LLM_MODEL` - имя модели (например `gpt-4o-mini`)
- `LLM_API_KEY` - ключ провайдера (универсально)
- `XAI_API_KEY` - ключ xAI (можно использовать вместо `LLM_API_KEY` для `LLM_PROVIDER=grok`)
- `LLM_BASE_URL` - optional URL для OpenAI-compatible endpoint (для `grok` по умолчанию `https://api.x.ai/v1`)
- `LLM_TEMPERATURE` - температура
- `LLM_MAX_TOKENS` - лимит токенов ответа
- `LLM_TIMEOUT_SECONDS` - таймаут запроса
- `LLM_MAX_RETRIES` - retries
- `LLM_FALLBACK_TO_RULE_BASED` - fallback на rule-based анализатор при ошибке LLM

По умолчанию `LLM_ENABLED=false`, и используется детерминированный rule-based analyzer.
Текущая runtime-конфигурация видна в UI на странице `Settings` в блоке `LLM Runtime (ENV)`.

Пример для Grok:

```env
LLM_ENABLED=true
LLM_PROVIDER=grok
LLM_MODEL=grok-2-latest
XAI_API_KEY=your_xai_key
# LLM_BASE_URL можно не задавать: автоматически будет https://api.x.ai/v1
```

## Key API Endpoints

- `POST /api/sessions`
- `POST /api/sessions/{session_id}/analyze`
- `GET /api/sessions/{session_id}`
- `POST /api/sessions/{session_id}/confirm`
- `GET /api/projects`
- `GET /api/settings`
- `PUT /api/settings/tokens`
- `POST /api/settings/sync/jira`
- `GET /api/settings/employees`
- `GET /api/settings/projects`
- `GET /api/health`
- `GET /api/metrics`

## Required Branching Behavior

Implemented in LangGraph flow at `backend/app/application/agent/orchestrator.py` and branch rules in `branch_logic.py`:

1. action-items branch
2. follow-up branch
3. confidence branch

Each transition appends structured trace with step, reason, decision and input snapshot.

## Security Controls

- Transcript/context treated as untrusted data.
- Injection-like phrases logged as warnings.
- Side effects blocked in low-confidence review mode.
- Tool operations available only through fixed MCP tool map.
- Delete actions in UI require explicit user confirmation.
- Ambiguous assignee/calendar-slot decisions are surfaced as option lists with custom input support.

## Tests

```bash
cd backend
pytest -q
```

Includes:

- Unit tests for validators/security/branching/normalization/duplicate logic
- Integration tests for all 8 mandatory branch scenarios

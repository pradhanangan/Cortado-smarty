# Cortado Smarty

A FastAPI service that generates marketing copy (tri-fold pamphlet text) for an event by
prompting a locally-hosted LLM served through [Ollama](https://ollama.com).

## Environment & running

- Python env is managed via Conda (see `.vscode/settings.json`): `conda create -n cortado-smarty python=3.11`.
- Install deps: `pip install -r requirements.txt` (core: FastAPI, uvicorn, httpx).
- Run the API from the repo root: `uvicorn src.main:app --reload`.
- The service calls an Ollama server, configured via `OLLAMA_BASE_URL` (default
  `http://127.0.0.1:11434`) and `OLLAMA_MODEL` (default `phi`) env vars — see `.env.example` and
  `src/services/third_party_service.py`. Without Ollama running/reachable, the
  `/generate_event_description` endpoint raises an `httpx.HTTPError`/`HTTPStatusError`, which the
  route maps to a 502 response.

## Testing

- Install dev deps: `pip install -r requirements-dev.txt` (adds `pytest`, `pytest-asyncio`).
- Run the full suite: `pytest` (config lives in `pyproject.toml`, `asyncio_mode = "auto"` so
  `async def test_...` functions work without explicit markers).
- Run a single test: `pytest tests/test_third_party_service.py::test_generate_event_description_raises_on_non_200_status`.
- Route tests (`tests/test_event_routes.py`) use `TestClient` + `app.dependency_overrides` to stub
  `get_third_party_service` rather than hitting a real Ollama instance.
- Service tests (`tests/test_third_party_service.py`) monkeypatch `httpx.AsyncClient` with a fake
  streaming client/response — follow this pattern rather than making real network calls.

No linter or CI config currently exists in this repo.

## Architecture

- `src/main.py` — FastAPI app entrypoint; wires up routers only. Add new route modules here via
  `app.include_router(...)`.
- `src/api/` — route/controller layer. Routes define the Pydantic request models, call into a
  service, and translate service/library exceptions into `HTTPException`s. Business logic does
  not belong here.
- `src/services/` — integration/business logic layer. `ThirdPartyService` builds the LLM prompt,
  streams a chat completion from Ollama's `/api/chat` endpoint (`httpx` streaming + line-by-line
  JSON parsing), and aggregates streamed content chunks into a single response string.

When adding a new endpoint, follow the existing pattern: define a Pydantic request model in the
route module, instantiate/call a service class for the actual work, and catch `httpx.HTTPError`
to return a 502 with the exception detail.

## Conventions

- Route modules expose an `APIRouter` named `router`; `main.py` imports and includes it.
- Services are provided to routes via FastAPI `Depends` (e.g. `get_third_party_service` in
  `event_routes.py`), not instantiated at module load — this keeps them mockable in tests via
  `app.dependency_overrides`.
- Prompts sent to the LLM are built by a small helper function in the service module
  (`_build_prompt` in `third_party_service.py`), kept separate from the HTTP/streaming logic.
- Non-200 responses from Ollama raise via `response.raise_for_status()` rather than returning an
  error payload, so callers consistently get an `httpx.HTTPError` subtype that the route layer
  translates into a 502.

# FastAPI for the MTS web layer

**Status:** accepted (2026-12-06)

MTS moves its API layer (`src/mts/api/`, about 190 lines) from Flask to FastAPI, with server-rendered
Jinja2 + htmx pages for the TRL6 web UI. FastAPI wins on every P0/P1 item of the TRL6 to-do list where
the framework matters (OpenAPI generated from the code, Swagger UI, request validation, structured
logging), four other EDEN services use it, and it is what the maintainer prefers. Django's real
advantages (users, sessions, admin, a copyable job system in MES) only pay off for P2/P3 work (login,
async jobs, curator review, crosswalk editing) that may slip past January 2027.

## Considered options

- **Django + Django Ninja**: the strongest alternative. Ninja gives FastAPI-style Pydantic validation and
  automatic OpenAPI/Swagger, and Django adds users, sessions, admin and an ORM. Choose this instead if
  login, curator review or crosswalk editing become P0/P1.
- **Django + DRF** (as MES): OpenAPI needs `drf-spectacular` with annotations; DRF's built-in generator,
  which MES uses, is deprecated.
- **Stay on Flask**: no rewrite, but OpenAPI, Swagger UI and request validation all need extensions or
  hand-written code.

## Consequences

- `mts.core` stays framework-free; only the API layer and `tests/test_api.py` change.
- Uvicorn has no request timeout and Starlette no global body-size limit: transformations run in worker
  processes with a configurable timeout, nginx caps the body at 2 MiB and MTS keeps its own size checks.
- `docs/openapi.yaml` is removed; the OpenAPI is generated from the code and not committed (as in MES
  and `eden-ffis`). The docs site shows it, generated at build time, and the README sentence calling
  the YAML "the contract" changes.

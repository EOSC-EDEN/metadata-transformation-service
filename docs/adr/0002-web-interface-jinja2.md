# Web interface: Jinja2 templates in the FFIS/MES look

**Status:** accepted (2026-12-09)

Refines ADR 0001, which chose "server-rendered Jinja2 + htmx pages" for the web interface before the
sister services' interfaces were looked at.

MTS renders its web interface on the server with Jinja2 templates (`src/mts/web/`), served at `/` by the
same FastAPI app as the API. The handler calls `TransformationService` directly, not the REST API. The
pages copy the look of FFIS and MES (EDEN logo, dark header, cards, colours) so the three services read
as one family. The first version uses plain HTML forms that work without JavaScript; htmx comes last, as
an enhancement on the same templates.

FFIS and MES instead serve one static `index.html` whose JavaScript calls their REST API. We chose
templates for MTS because the logic stays in Python next to the code it calls, the pages work and can be
tested (`TestClient` + `lxml.html`) without a browser or JavaScript, and form handling is a few lines per
step. The price is that MTS differs from its sister services in how its interface is built, though not
in how it looks.

## Considered options

- **Static page + REST API (FFIS/MES pattern)**: same structure as the sister services, no `jinja2`
  dependency, and the interface can only do what the API offers. Not chosen: all logic (form handling,
  rendering the report, the download) in hand-written JavaScript without tests that run in pytest.
- **htmx from the start** (as ADR 0001 said): no reloads, the file input keeps its file. Postponed, not
  rejected: it builds on the same templates and handler (a fragment on `HX-Request`), so adding it last
  throws nothing away and keeps every earlier step working without JavaScript.

## Consequences

- `jinja2` becomes a main dependency, and `pyproject.toml` lists the templates and static files as
  package data; without that the Docker image (`pip install .`) has no templates.
- The web interface reuses the API's Pydantic option model and error codes, but not its HTTP layer:
  errors are rendered in the page, and the size middleware answers HTML on `/` and JSON elsewhere.
- Nothing is stored on the server: the download is a `data:` link in the result page.
- Keeping the look in line with FFIS/MES is manual: the CSS and the logo are copied, not shared.

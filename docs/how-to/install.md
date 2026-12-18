# Install with or without the web interface

MTS is a Python package (Python 3.14 or later) with optional extras. The core and the REST API are
always installed; the extras add a server, the web interface and tools.

| Extra | Adds | Choose it for |
|---|---|---|
| (none) | The core and the REST API (`mts.api:create_app`) | Running MTS in your own ASGI server, or using the core [from Python](python.md) |
| `server` | Uvicorn | Running the service |
| `web` | Jinja2: the web interface at `/` | Demos and testing; installed in the Docker image by default |
| `dev` | pytest, Ruff, build and the test tools | Development |
| `dev-ui` | pytest-playwright, for the optional [browser tests](browser-tests.md) of the web interface | Trying out layout changes; probably more than most changes need |
| `docs` | MkDocs with Material | Building this documentation |

Without `web`, `/` answers 404 and the REST API is unchanged.

## With pip

From the project directory:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[server,web]'     # add dev for development
uvicorn --factory mts.api:create_app --port 5000
```

For the REST API only, install `'.[server]'`.

## With uv

```bash
uv run --extra server --extra web uvicorn --factory mts.api:create_app --reload --port 5000
```

`uv run` creates the environment and installs the extras you name. Leave out `--extra web` for the
REST API only.

## With Docker

The image installs the extras in the build argument `MTS_EXTRAS`, by default `server,web`:

```bash
MTS_EXTRAS=server docker compose up --build -d     # REST API only
```

See [Run with Docker Compose](docker-compose.md).

## Resources

The schemas, crosswalks and converters are not part of the Python package: MTS reads them from
`resources/` in the working directory. When you install the package elsewhere, keep that directory
or point `MTS_RESOURCE_PATH` to another one (see [Configuration](../reference/configuration.md)).

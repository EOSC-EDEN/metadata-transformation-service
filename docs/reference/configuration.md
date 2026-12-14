# Configuration

MTS reads its settings from environment variables when it starts. In Python, the same settings are
the fields of `mts.config.Config`; `Config.from_env()` reads them from the environment, and
`create_app()` uses that by default.

## Environment variables

| Variable | `Config` field | Default | Meaning |
|---|---|---|---|
| `MTS_RESOURCE_PATH` | `resource_path` | `resources` (`/app/resources` in the Docker image) | Directory with the catalog, schemas, crosswalks and converters. A relative path is resolved against the working directory. |
| `MTS_MAX_METADATA_BYTES` | `max_metadata_bytes` | `1000000` | Largest record, in UTF-8 bytes. See [Set size limits](../how-to/limits.md). |
| `MTS_MAX_REQUEST_BYTES` | `max_request_bytes` | `2000000` | Largest HTTP request body. See [Set size limits](../how-to/limits.md). |

The resources are managed by the operator and are not part of the Python package. MTS loads all
schemas from this directory and downloads nothing at run time.

## Build arguments

| Argument | Default | Meaning |
|---|---|---|
| `MTS_EXTRAS` | `server,web` | Extras installed in the image. `server` gives the REST API only. See [Install](../how-to/install.md). |

Docker Compose passes `MTS_EXTRAS` from the shell or from a `.env` file next to `compose.yml`.
Rebuild after changing it.

## Docker Compose variables

| Variable | Default | Meaning |
|---|---|---|
| `MTS_PORT` | `5000` | Host port on which Compose publishes MTS, on all the host's interfaces. Inside the container MTS always listens on 5000. |

Set it in the shell or in `.env`, like `MTS_EXTRAS`.

## Docker image

| Setting | Value |
|---|---|
| Port | 5000 (Compose publishes it on host port `MTS_PORT`) |
| Server | Uvicorn, 2 workers |
| User | `mts` (uid 10001), not root |
| Resources | `/app/resources`; Compose mounts `./resources` there read-only |
| Health check (Compose) | `GET /health` every 30 seconds |

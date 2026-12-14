# Run with Docker Compose

Run MTS in a single container with Docker Compose. You need Docker with the Compose plugin.

## Start and stop

From the project directory:

```bash
docker compose up --build -d
curl http://localhost:5000/health
docker compose logs -f mts
```

`/health` answers `{"status":"ok"}` once MTS has started. The service is published on port 5000
of all the host's interfaces, so other machines can reach it too unless a firewall blocks the port:

| Address | What |
|---|---|
| <http://localhost:5000/> | The [web interface](../tutorials/web-interface.md) |
| <http://localhost:5000/docs> | Swagger UI; ReDoc at `/redoc`, the OpenAPI document at `/openapi.json` |
| <http://localhost:5000/api/v1/> | The [REST API](../reference/rest-api.md) |

Stop the service with:

```bash
docker compose down
```

Compose checks `/health` every 30 seconds; `docker compose ps` shows the container as `healthy`
or `unhealthy`.

## Use another port

To publish MTS on another host port, for example when 5000 is taken, set `MTS_PORT`:

```bash
MTS_PORT=8000 docker compose up -d
curl http://localhost:8000/health
```

Or set `MTS_PORT=8000` in a `.env` file next to `compose.yml`. Inside the container MTS still listens
on 5000. Run `docker compose down` first if MTS is already running on the old port.

## Change the catalog

`./resources` is mounted read-only into the container, so you can edit the catalog, schemas and
stylesheets without rebuilding. Restart to load them:

```bash
docker compose restart mts
```

See [Add a schema or crosswalk](add-a-crosswalk.md).

## Change the code

The Python code and its dependencies are part of the image. Rebuild after changing them:

```bash
docker compose up --build -d
```

## Leave out the web interface

The image installs the extras in the build argument `MTS_EXTRAS`, by default `server,web`. For an
image with only the REST API:

```bash
MTS_EXTRAS=server docker compose up --build -d
```

Or set `MTS_EXTRAS=server` in a `.env` file next to `compose.yml`. It is a build argument, so rebuild
after changing it. See [Install with or without the web interface](install.md).

## Run with rootless Podman at SURF

This section is for SURF's own VMs, which run containers with rootless Podman instead of Docker.
Elsewhere, use Docker Compose as described above and skip it.

`podman compose` runs `compose.yml` through an external compose provider. If that provider is
`docker-compose`, it needs Podman's API socket for your user:

```bash
systemctl --user enable --now podman.socket
MTS_PORT=8000 podman compose up --build -d
```

### `setgroups: Invalid argument`

The image runs as UID/GID 10001. If your subordinate ID range (`/etc/subuid`) is smaller, the
container does not start: `crun: setgroups: Invalid argument`. The easiest solution is to run as an
ID inside your range, with a `compose.override.yml` next to `compose.yml` (git ignores it):

```yaml
services:
  mts:
    user: "1000:1000"
```

## Serve the documentation from MTS

By default the web interface links to the documentation on GitHub Pages, which shows `main`. To serve
the documentation of the version you run, on the same port as MTS, build it from your checkout:

```bash
docker run --rm -v "$PWD":/src -w /src python:3.14-slim \
  sh -c "pip install -q '.[docs]' && mkdocs build"
```

With Podman, use `podman run`, the image `docker.io/library/python:3.14-slim` and `-v "$PWD":/src:Z`.
This writes `site/`, which git ignores. Mount it in a `compose.override.yml` and point the links at it:

```yaml
services:
  mts:
    volumes:
      - ./site:/app/site:ro
    environment:
      MTS_DOCS_DIR: /app/site
      MTS_DOCS_URL: /documentation/
```

If the override already sets `user` (see above), add these keys under the same `mts:`. Then run
`docker compose up -d`. The documentation is at `/documentation/`; `/docs` stays the API's Swagger UI.
Build it again after each update of the checkout.

## In production

The container runs Uvicorn with two workers as a non-root user. Run it behind a reverse proxy that
terminates HTTPS, and see [Set size limits](limits.md) for the proxy's body limit. All settings are in
[Configuration](../reference/configuration.md).

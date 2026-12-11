FROM python:3.14-slim

# Extras to install: "server,web" (default) or "server" for the REST API only.
ARG MTS_EXTRAS=server,web

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MTS_RESOURCE_PATH=/app/resources
RUN apt-get update && apt-get install -y --no-install-recommends libstdc++6 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir ".[${MTS_EXTRAS}]" \
    && useradd --create-home --uid 10001 mts
COPY resources ./resources
USER mts
EXPOSE 5000
CMD ["uvicorn", "--factory", "mts.api:create_app", "--host", "0.0.0.0", "--port", "5000", "--workers", "2"]

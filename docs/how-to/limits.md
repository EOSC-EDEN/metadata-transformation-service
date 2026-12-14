# Set size limits

MTS refuses records and requests above two configurable limits:

| Variable | Default | Counts |
|---|---|---|
| `MTS_MAX_METADATA_BYTES` | 1000000 | The record itself, in UTF-8 bytes, in the core, the API and the web interface |
| `MTS_MAX_REQUEST_BYTES` | 2000000 | The whole HTTP body, including the JSON envelope or the multipart upload around the record |

Set `MTS_MAX_REQUEST_BYTES` somewhat higher than `MTS_MAX_METADATA_BYTES`, so a record at the
metadata limit still fits in a request. Both must be positive. A running instance reports its limits
at `GET /api/v1/capabilities`.

## Set them

As environment variables before MTS starts, for example in `compose.yml`:

```yaml
services:
  mts:
    environment:
      MTS_MAX_METADATA_BYTES: "500000"
      MTS_MAX_REQUEST_BYTES: "1000000"
```

or with `Config(max_metadata_bytes=…, max_request_bytes=…)` when you
[use the core from Python](python.md).

## What a client sees

Both limits answer `413 Content Too Large`. The REST API answers in JSON:

=== "Record too large"

    ```json
    {"error": {"code": "metadata_too_large", "message": "Metadata exceeds configured limit", "stage": "request"},
     "report": {"status": "failed", "steps": []}}
    ```

=== "Request too large"

    ```json
    {"error": {"code": "413", "message": "Request exceeds the configured size limit"},
     "report": {"status": "failed", "steps": []}}
    ```

The web interface shows the form again with the message. MTS checks the request limit against the
`Content-Length` header, before it reads the body.

## Behind a reverse proxy

Let the proxy allow a little more than `MTS_MAX_REQUEST_BYTES`, so requests just over the limit
reach MTS and get its JSON error instead of the proxy's own error page. With the defaults, in nginx:

```nginx
client_max_body_size 2m;
```

`2m` is 2,097,152 bytes, just above the default 2,000,000. The proxy's limit also covers requests
without a `Content-Length` header.

## No time limit yet

MTS has no request timeout: a very slow transformation runs until it finishes. Use the proxy's
timeout (`proxy_read_timeout` in nginx) to stop clients from waiting indefinitely.

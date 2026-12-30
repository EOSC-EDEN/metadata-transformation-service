# First transformation with curl

Start MTS, see which transformations it offers, transform a DataCite record to Dublin Core with the
REST API and read the report. You need Docker with the Compose plugin, `curl` and Python 3 (for
`python3 -m json.tool`, which prints the JSON readably).

## 1. Start MTS

From the project directory:

```bash
docker compose up --build -d
curl http://localhost:5000/health
```

```json
{"status":"ok"}
```

If `curl` cannot connect, wait a few seconds: MTS loads and checks its catalog when it starts.

## 2. See what it can do

```bash
curl -s http://localhost:5000/api/v1/schemas | python3 -m json.tool
```

```json
{
    "schemas": [
        {
            "id": "datacite-4.1",
            "family": "datacite",
            "version": "4.1",
            "title": "DataCite",
            "is_default": false,
            "formats": ["xml", "json"]
        },
        {
            "id": "oai-dc",
            "family": "oai-dc",
            "version": "2.0",
            "title": "Simple Dublin Core",
            "is_default": true,
            "formats": ["xml", "json"]
        },
        ...
    ]
}
```

Each schema has an `id`, which requests use, a `title` for people, and the serialization formats MTS
can read and write for it. `/api/v1/crosswalks` lists the transformations between schemas; from
DataCite 4.1 to Dublin Core that is `datacite-to-dc`.

## 3. Transform a record

Upload the example DataCite record and ask for Dublin Core, with the crosswalk to use:

```bash
curl -s http://localhost:5000/api/v1/transform/upload \
  -F source_schema=datacite-4.1 \
  -F target_schema=oai-dc \
  -F crosswalk_id=datacite-to-dc \
  -F file=@examples/inputs/datacite.xml \
  | python3 -m json.tool
```

The answer has three parts: the transformed record in `metadata` (a string), its `media_type`, and the
`report`:

```json
{
    "metadata": "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<oai_dc:dc ...>\n   <dc:identifier>10.1234/mts-example</dc:identifier>\n ...",
    "media_type": "application/xml",
    "report": {
        "status": "success_with_warnings",
        "crosswalk": {
            "id": "datacite-to-dc",
            "version": "2.0.0",
            ...
        },
        ...
    }
}
```

Formats default to XML. Add `-F output_format=json` to get Dublin Core as JSON.

## 4. Read the report

`status` is `success_with_warnings`: the output is valid Dublin Core, but not everything in the record
was carried over. `warnings` says where to look:

```json
"warnings": [
    "Crosswalk flattened or omitted source fields. See field_mappings."
]
```

`steps` shows what MTS did, in order: it validated the record against DataCite 4.1, selected the
crosswalk you named, ran it and validated the result against Dublin Core.

```json
"steps": [
    {"stage": "source_validation", "status": "passed"},
    {"stage": "crosswalk_selection", "status": "passed", "crosswalk_id": "datacite-to-dc"},
    {"stage": "transformation", "status": "passed", "operation_id": "datacite-to-dc"},
    {"stage": "target_validation", "status": "passed"}
]
```

`field_mappings` says what happened to each field of the record. Here the DOI was kept, but its type
was dropped, because Simple Dublin Core has no place for it:

```json
{
    "source": "identifier/@identifierType",
    "target": null,
    "outcome": "omitted",
    "count": 1,
    "reason": "The identifier value carries no scheme attribute."
}
```

[REST API → Responses](../reference/rest-api.md#responses) describes every field of the report.

## 5. Next

- [Transform between DataCite and Dublin Core](../how-to/datacite-dublin-core.md): the other
  directions and JSON.
- [Transform a record in the web interface](web-interface.md): the same in the browser.
- [OpenAPI](../reference/openapi.md): every endpoint and field.

Stop MTS with `docker compose down`.

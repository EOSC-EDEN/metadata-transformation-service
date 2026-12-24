# Transform between DataCite and Dublin Core

Transform a record between DataCite 4.1 and Dublin Core (`oai-dc`), in XML or JSON, with the bundled
crosswalks and converters. Start MTS (see [Run with Docker Compose](docker-compose.md)) and run the
commands below from the project root. Every response contains the serialized metadata and the
transformation report. The schemas and JSON profiles are described in
[Bundled schemas and crosswalks](../reference/catalog.md).

## datacite-4.1 XML → oai-dc JSON

```bash
curl -s http://localhost:5000/api/v1/transform/upload \
  -F source_schema=datacite-4.1 \
  -F target_schema=oai-dc \
  -F crosswalk_id=datacite-to-dc \
  -F input_format=xml \
  -F output_format=json \
  -F file=@examples/inputs/datacite.xml \
  | python3 -m json.tool
```

Expected output metadata: `examples/outputs/datacite-to-dc-xml-to-json.json`.

## datacite-4.1 JSON → oai-dc XML

```bash
curl -s http://localhost:5000/api/v1/transform/upload \
  -F source_schema=datacite-4.1 \
  -F target_schema=oai-dc \
  -F crosswalk_id=datacite-to-dc \
  -F input_format=json \
  -F output_format=xml \
  -F file=@examples/inputs/datacite.json \
  | python3 -m json.tool
```

Expected output metadata: `examples/outputs/datacite-to-dc-json-to-xml.xml`.

## datacite-4.1 JSON → oai-dc JSON

```bash
curl -s http://localhost:5000/api/v1/transform/upload \
  -F source_schema=datacite-4.1 \
  -F target_schema=oai-dc \
  -F crosswalk_id=datacite-to-dc \
  -F input_format=json \
  -F output_format=json \
  -F file=@examples/inputs/datacite.json \
  | python3 -m json.tool
```

Expected output metadata: `examples/outputs/datacite-to-dc-json-to-json.json`.

## oai-dc XML → datacite-4.1 JSON

```bash
curl -s http://localhost:5000/api/v1/transform/upload \
  -F source_schema=oai-dc \
  -F target_schema=datacite-4.1 \
  -F crosswalk_id=dc-to-datacite \
  -F input_format=xml \
  -F output_format=json \
  -F file=@examples/inputs/dublincore.xml \
  | python3 -m json.tool
```

Expected output metadata: `examples/outputs/dc-to-datacite-xml-to-json.json`.

## oai-dc JSON → datacite-4.1 XML

```bash
curl -s http://localhost:5000/api/v1/transform/upload \
  -F source_schema=oai-dc \
  -F target_schema=datacite-4.1 \
  -F crosswalk_id=dc-to-datacite \
  -F input_format=json \
  -F output_format=xml \
  -F file=@examples/inputs/dublincore.json \
  | python3 -m json.tool
```

Expected output metadata: `examples/outputs/dc-to-datacite-json-to-xml.xml`.

## oai-dc JSON → datacite-4.1 JSON

```bash
curl -s http://localhost:5000/api/v1/transform/upload \
  -F source_schema=oai-dc \
  -F target_schema=datacite-4.1 \
  -F crosswalk_id=dc-to-datacite \
  -F input_format=json \
  -F output_format=json \
  -F file=@examples/inputs/dublincore.json \
  | python3 -m json.tool
```

Expected output metadata: `examples/outputs/dc-to-datacite-json-to-json.json`.


## Conversion without a schema change

```bash
curl -s http://localhost:5000/api/v1/transform/upload \
  -F source_schema=oai-dc \
  -F target_schema=oai-dc \
  -F input_format=json \
  -F output_format=xml \
  -F file=@examples/inputs/dublincore.json \
  | python3 -m json.tool
```

Source and target are the same schema, so there is no `crosswalk_id`. This returns
`report.crosswalk: null` and one entry in `report.conversions`.
Swap formats and use `dublincore.xml` for the reverse. Use `datacite-4.1` and
its corresponding example inputs for DataCite conversion.

All cross-schema examples above name one of the same two crosswalks, whatever the
input and output formats: `datacite-to-dc` for DataCite → DC and `dc-to-datacite` in
reverse. Between different schemas `crosswalk_id` is required.
Browse http://localhost:5000/api/v1/converters to inspect direct conversions.

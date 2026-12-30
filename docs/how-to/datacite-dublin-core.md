# Transform between DataCite and Dublin Core

Transform a record between DataCite (4.1 or 4.7) and Dublin Core (`oai-dc`), in XML or JSON, with the bundled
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

## datacite-4.7 JSON → oai-dc XML

DataCite 4.7 JSON is DataCite's own JSON, as InvenioRDM exports it, and covers the whole kernel.

```bash
curl -s http://localhost:5000/api/v1/transform/upload \
  -F source_schema=datacite-4.7 \
  -F target_schema=oai-dc \
  -F crosswalk_id=datacite-4.7-to-dc \
  -F input_format=json \
  -F output_format=xml \
  -F file=@examples/inputs/datacite-full-4.7.json \
  | python3 -m json.tool
```

Expected output metadata: `examples/outputs/datacite-full-4.7-json-to-oai-dc.xml`. For the reverse
with JSON output, use `dc-to-datacite-4.7` and `examples/inputs/dublincore.xml`:
`examples/outputs/dc-to-datacite-4.7-xml-to-json.json`.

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

Each cross-schema example above names the crosswalk of its schema pair, whatever the
input and output formats: `datacite-to-dc` or `datacite-4.7-to-dc` for DataCite → DC, and
`dc-to-datacite` or `dc-to-datacite-4.7` in reverse. Between different schemas `crosswalk_id` is required.
Browse http://localhost:5000/api/v1/converters to inspect direct conversions.

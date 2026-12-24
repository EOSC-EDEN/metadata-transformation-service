# REST API

The Metadata Transformation Service (MTS) provides a REST API for transforming metadata between schemas and serialization formats.

All endpoints are relative to the service root (e.g. `http://localhost:5000`). The API accepts metadata as a JSON request body (`/transform`) or as a file upload (`/transform/upload`). Responses are returned in JSON, with transformed metadata included as a serialized string.

The API contract is the OpenAPI document generated from the code. See the [OpenAPI reference](openapi.md), or `/docs` on a running instance.

## Transformation

| Endpoint | Description |
|---|---|
| `POST /api/v1/transform` | Transform one metadata record sent as JSON (`application/json`), with the record in `metadata`. |
| `POST /api/v1/transform/upload` | The same, with the record uploaded as `file` (`multipart/form-data`). |

The following parameters are supported:

| Parameter | Required | Description |
|---|---|---|
| `metadata` | Yes, for `/transform` | Input metadata as a serialized string in the JSON body. |
| `file` | Yes, for `/transform/upload` | Input metadata as an uploaded UTF-8 file. |
| `source_schema` | Yes | Identifier of the source metadata schema (e.g. `datacite-4.1`). |
| `target_schema` | Yes | Identifier of the target metadata schema (e.g. `oai-dc`). |
| `input_format` | No | Input serialization format (e.g. `xml` or `json`). Defaults to `xml`. |
| `output_format` | No | Output serialization format (e.g. `xml` or `json`). Defaults to `xml`. |
| `crosswalk_id` | When the schemas differ | Identifier of the crosswalk to run (see `GET /api/v1/crosswalks`). Required when `source_schema` and `target_schema` differ, even if only one crosswalk connects them: MTS never picks one by itself. Leave it out when they are the same. |

For example, to transform DataCite XML metadata to Dublin Core JSON:

```bash
curl http://localhost:5000/api/v1/transform/upload \
  -F source_schema=datacite-4.1 \
  -F target_schema=oai-dc \
  -F crosswalk_id=datacite-to-dc \
  -F input_format=xml \
  -F output_format=json \
  -F file=@examples/inputs/datacite.xml
```

The service also supports serialization conversion without changing the metadata schema by specifying the same source and target schema; no `crosswalk_id` is needed then.

Without `crosswalk_id` for different schemas the request fails with `400` and the code `invalid_request`. Naming the crosswalk keeps a client's results stable: when an instance adds a second crosswalk between the same schemas, a client that names its crosswalk keeps getting the same one.

See [Transform between DataCite and Dublin Core](../how-to/datacite-dublin-core.md) for more examples.

## Service information

| Endpoint | Description |
|---|---|
| `GET /health` | Service health check. |
| `GET /api/v1/schemas` | List available metadata schemas and their supported formats. |
| `GET /api/v1/crosswalks` | List available metadata crosswalks, including their source and target schemas, versions, supported formats, and notes. |
| `GET /api/v1/converters` | List available serialization converters and their supported schemas and formats. |
| `GET /api/v1/capabilities` | Retrieve service capabilities: configured limits, input methods, input/output formats, and the same schemas and crosswalks as `/api/v1/schemas` and `/api/v1/crosswalks`. The web interface shows them as *Service info*. |

## Responses

Successful transformations return `200 OK` with the transformed metadata and a structured report.

The response includes:

| Field | Description |
|---|---|
| `metadata` | Transformed metadata as a serialized string (XML or JSON). |
| `media_type` | Media type of the output metadata. |
| `report.status` | Transformation status (`success` or `success_with_warnings`). |
| `report.crosswalk` | Information about the applied crosswalk, or `null` if no crosswalk was needed. |
| `report.steps` | Information about the transformation steps performed. |
| `report.warnings` | Warnings generated during the transformation. |
| `report.field_summary` | Number of source fields per outcome in `report.field_mappings` (`mapped`, `normalized`, `flattened`, `omitted`). `unsupported` is always `null`: MTS doesn't detect those fields yet. |
| `report.schema_transformation` | Whether a schema transformation was performed. |
| `report.serialization_transformation` | Whether serialization conversion was performed. |
| `report.conversions` | Information about serialization conversions performed. |

The [OpenAPI reference](openapi.md) lists every field, including `report.source_schema`, `report.target_schema` and `report.field_mappings`.

### Field mappings

The shared DataCite 4.1 and 4.7 to Simple Dublin Core stylesheet returns record-specific rows in
`report.field_mappings`. Each row contains the source path relative to the DataCite
resource, target field (null for omissions), outcome, occurrence count and reason.
Rows are grouped by source, target, outcome and reason. Counts describe source
occurrences, so one flattened parent and its children can appear in separate rows.
For example, the full fixture reports 22 omitted contributor roles and three
omitted title types. Absent fields have no rows. The outcomes are `mapped`,
`normalized`, `flattened` and `omitted`. Omission or flattening produces a summary
warning. General crosswalk limitations remain in `report.crosswalk.notes`.

These rows describe the native XML crosswalk step. When requesting flat DC JSON,
also inspect `report.warnings` for serialization losses such as per-value language
tags. For operations without field reporting the list is empty. Save the whole
API response to retain both metadata and its report.

Crosswalk listings include a short `title`, a `description` for selection and `notes` for mapping details and limitations. Instance owners set them in `resources/catalog.json`; older entries return an empty description. `is_default` marks the crosswalk the web interface preselects when several connect the same schemas; the API doesn't use it.

### Choosing a schema release

Group the entries from `GET /api/v1/schemas` by `family` and display their
`title` and `version` values (for example "DataCite 4.7"). Preselect the compatible release with `is_default: true` when
available. Filter destinations by the selected format and registered crosswalks.
Submit the selected release IDs in `source_schema` and `target_schema`.
The report records both releases (ID, family and version). Adding a release to
a family does not move its default. Set exactly one default per family in
`resources/catalog.json`. Legacy entries without a family use their own ID
and default to themselves if they are the only release in that family.

The default DataCite release is 4.7. Both reverse routes use the same
`dc-to-datacite.xsl` for the six-field Simple Dublin Core profile. Select
`target_schema=datacite-4.7` for XML output. Both XML and flat JSON Dublin Core
inputs are supported. DataCite 4.1 also supports its existing minimal JSON output.
The target XSD checks the resource type. For example, Dataset is accepted by
both releases and Preprint is accepted by 4.7 only. The shared profile requires
one DOI, publisher, four-digit year and general resource type, plus creator and
title. Optional DataCite publisher identifiers cannot be inferred from a DC name.

## Errors

Invalid requests or failed transformations return a JSON error response containing an `error` object and a transformation `report`.

| HTTP status | Description |
|---|---|
| `400 Bad Request` | Invalid request, including a wrong content type. Sending a file to `/transform` instead of `/transform/upload` gives this error. |
| `413 Content Too Large` | Request exceeds the configured size limits. |
| `422 Unprocessable Content` | Source validation, transformation, or target validation failed. |
| `500 Internal Server Error` | Unexpected service error. |

The `error` object contains a `code`, a `message`, optionally a `stage` identifying where the failure occurred, and for invalid requests `details`: the invalid fields, each with `field`, `message` and `type`.

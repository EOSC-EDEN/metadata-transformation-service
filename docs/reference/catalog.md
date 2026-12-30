# Bundled schemas and crosswalks

The catalog in `resources/catalog.json` that ships with MTS. An operator can change it (see
[Add a schema or crosswalk](../how-to/add-a-crosswalk.md)); a running instance lists its own catalog
at `GET /api/v1/schemas`, `/api/v1/crosswalks` and `/api/v1/converters`.

## Schemas

| ID | Title | Family | Version | Default in family | Formats |
|---|---|---|---|---|---|
| `datacite-4.1` | DataCite | `datacite` | 4.1 | no | XML, JSON |
| `datacite-4.7` | DataCite | `datacite` | 4.7 | yes | XML, JSON |
| `oai-dc` | Simple Dublin Core | `oai-dc` | 2.0 | yes | XML, JSON |

`oai-dc` is Simple Dublin Core in an OAI-PMH `oai_dc` wrapper. DataCite 4.1 is there because the
first reference example used it, not because it is the newest release.

## Crosswalks

| ID | Title | Version | From | To |
|---|---|---|---|---|
| `datacite-to-dc` | Discovery export (default) | 2.0.0 | `datacite-4.1` | `oai-dc` |
| `datacite-to-dc-demo` | Discovery export (demo copy) | 2.0.0 | `datacite-4.1` | `oai-dc` |
| `datacite-4.7-to-dc` | Discovery export | 1.0.0 | `datacite-4.7` | `oai-dc` |
| `dc-to-datacite` | Basic DataCite record | 1.0.0 | `oai-dc` | `datacite-4.1` |
| `dc-to-datacite-4.7` | Basic DataCite record | 1.0.0 | `oai-dc` | `datacite-4.7` |

Each direction uses one stylesheet for both DataCite releases. Most pairs have one crosswalk, which is
therefore their default. `datacite-to-dc-demo` is a copy of `datacite-to-dc` with the same stylesheet:
it only exists so the web interface shows a choice between two crosswalks. Remove it once a pair has a
real second crosswalk.

**DataCite → Dublin Core** is an export for discovery. Names, titles, dates, relations and subjects
lose their qualifiers; agent identifiers, affiliations and related-item details are omitted; geometry,
version and funding are written as text. The report lists what happened to each field of the record
in `field_mappings` (see [REST API → Field mappings](rest-api.md#field-mappings)).

**Dublin Core → DataCite** builds a basic record from six fields. The input needs exactly one DOI,
publisher, four-digit year and DataCite general resource type, plus a creator and a title, or the
target validation fails. MTS does not invent missing values; arbitrary Dublin Core records need a
richer crosswalk. The target XSD also checks the resource type: `Dataset` is valid in both releases,
`Preprint` only in 4.7.

## Converters

| ID | Schema | From | To |
|---|---|---|---|
| `datacite-xml-to-json-v1` | `datacite-4.1` | XML | JSON |
| `datacite-json-to-xml-v1` | `datacite-4.1` | JSON | XML |
| `dc-xml-to-json-v1` | `oai-dc` | XML | JSON |
| `dc-json-to-xml-v1` | `oai-dc` | JSON | XML |
| `datacite-4.7-xml-to-json-v1` | `datacite-4.7` | XML | JSON |
| `datacite-4.7-json-to-xml-v1` | `datacite-4.7` | JSON | XML |

With these, a DataCite ↔ Dublin Core request can use any combination of XML and JSON on either side,
still through the same crosswalk.

### Dublin Core JSON

A flat, local format, not JSON-LD or a DCMI encoding. Each of the fifteen Dublin Core terms takes a
string or a non-empty array of strings. Output uses a string for one value and an array for several;
missing terms are left out. Unknown keys, nested objects, numbers, nulls and empty arrays are
rejected.

Per-value XML language tags are dropped, with a warning. `language` describes the resource and is not
filled from those tags.

### DataCite 4.7 JSON

DataCite's own JSON: the `attributes` of a DOI in the DataCite REST API, which InvenioRDM also exports
(`doi`, `creators[].name`, `types.resourceTypeGeneral`, `rightsList`, ...). It covers the whole 4.7
kernel and goes back to the same XML.

- **As strict as the XSD, no stricter.** A record gets the same verdict as JSON and as XML: the JSON
  Schema has the XSD's value lists, patterns and required properties, and nothing the XSD lacks. So a
  creator without a name is valid, because the XSD allows an empty `creatorName`, and a
  `nameIdentifier` needs no scheme, because the XSD declares it in a way that checks nothing.
- **`doi` is the identifier**, written as `<identifier identifierType="DOI">`. Another identifier type
  has no place in the JSON.
- **Names follow each format:** `schemeURI`, `valueURI`, `rightsURI` and `awardURI` in the XML are
  `schemeUri`, `valueUri`, `rightsUri` and `awardUri` in the JSON, and `xml:lang` is `lang`. One
  exception is DataCite's own: a related item's `relatedItemIdentifier` holds `schemeURI`, next to
  `relatedMetadataScheme` and `schemeType`.
- **Read as InvenioRDM writes it,** each with a warning: `valueURI` and `awardURI` (the XML spelling)
  and coordinates written as text. The output always uses the DataCite JSON names and numbers.
- **Fields of the REST API only** (`prefix`, `suffix`, `url`, `event`, `container`) are accepted and
  left out, each with a warning; `prefix` and `suffix` must match `doi`. `schemaVersion` is optional
  and always in the output.
- **An empty list** (`"subjects": []`) is the same as no list. An element with attributes but no text
  (`<awardNumber awardURI="..."/>`) has no text key in the JSON. A `<br/>` in a description is a
  newline.
- **XML that the JSON can't hold** stops the conversion with a message that names it: two points or
  places in one `geoLocation`, or attributes and child elements that the XSD allows only because it
  leaves an element untyped (`givenName`, `geoLocationPlace`, ...). `xsi:schemaLocation` is left out.

The JSON Schema is based on the DataCite 4.5 schema of
[inveniosoftware/datacite](https://github.com/inveniosoftware/datacite) (Revised BSD License).

### DataCite 4.1 JSON

A minimal profile shaped like the Invenio example, covering `identifier`, `creators`, `titles`,
`publisher`, `publicationYear` and `resourceType`. It is **not** the full Invenio or DataCite JSON
schema and does not accept their full examples: the converter rejects other fields and attributes.
Title language attributes are kept; control attributes such as `xsi:schemaLocation` are left out.

## Validation

XSD validation checks structure and data types, not whether a record is semantically right or a DOI
is registered. Dublin Core uses the OAI wrapper schema with a local definition of the Simple DC
elements; see `resources/schemas/README.md`.

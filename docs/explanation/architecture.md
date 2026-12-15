# Architecture

MTS is one Python package in three layers, with its catalog kept outside the package.

## Layers

| Layer | Package | Does |
|---|---|---|
| Core | `mts.core` | Loads the catalog, validates records and runs crosswalks and converters. No web framework. |
| REST API | `mts.api` | FastAPI: the JSON API, discovery and the generated OpenAPI document. |
| Web interface | `mts.web` | Optional (`web` extra): Jinja2 templates and htmx at `/`. |

The API and the web interface both call the core's `TransformationService` directly; the web
interface does not go through the REST API. Neither stores anything: a record lives only as long as
its request. Because the core has no web framework, you can also [use it from Python](../how-to/python.md).
The choices of FastAPI and of server-rendered templates are explained in
[ADR 0001](../adr/0001-fastapi.md) and [ADR 0002](../adr/0002-web-interface-jinja2.md).

## One transformation

A request names a source schema and format and a target schema and format. MTS checks the request,
then runs at most three operations: a converter into XML, the crosswalk, and a converter out of XML.
It validates the record before and after each change.

```mermaid
sequenceDiagram
    participant C as Client
    participant S as TransformationService
    participant V as Validator
    participant E as Engine (SaxonC)
    C->>S: record, source and target schema and format
    S->>S: check size and request
    S->>V: validate against source schema and format
    S->>S: choose crosswalk and converters from the catalog
    opt input is not XML
        S->>E: input converter (e.g. JSON → XML)
        S->>V: validate converted input
    end
    S->>E: crosswalk (XML → XML)
    opt output is not XML
        S->>V: validate crosswalk output
        S->>E: output converter (e.g. XML → JSON)
    end
    S->>V: validate against target schema and format
    S-->>C: output and transformation report
```

When source and target schema are the same, there is no crosswalk: MTS runs one converter, or only
validates and returns the record if the formats are the same too. A failure at any step stops the
transformation; the report names the stage (for example `source_validation`) and lists the steps
that passed.

MTS chooses everything before it runs anything: if a converter is missing, the request fails with
`no_converter` without running the crosswalk. There are no chains of converters and no route search,
so what runs is predictable from the catalog. Why crosswalks always run XML to XML is explained in
[Why crosswalks run XML to XML](xml-crosswalks.md).

## The catalog

The schemas, crosswalks and converters an instance offers are files in `resources/`, listed in
`resources/catalog.json`. The operator manages them; they are not part of the Python package.

- MTS loads the catalog once, at start-up, and checks it: unique IDs, existing files, one default
  release per schema family, and exactly one engine for each stylesheet. A catalog with errors stops
  MTS from starting, rather than failing on the first request.
- All schemas are local: MTS downloads nothing at run time.
- Discovery (`/api/v1/schemas`, `/crosswalks`, `/converters`) publishes the loaded catalog, including
  the formats each crosswalk supports, which MTS computes from the converters.

Integration with an external registry, such as the Metadata Schema and Crosswalk Registry (MSCR),
is planned but not built.

## Extension points

| To add | You add | Code change |
|---|---|---|
| A schema or crosswalk | Files and a catalog entry | None. See [Add a schema or crosswalk](../how-to/add-a-crosswalk.md). |
| A converter | A stylesheet and a catalog entry | None. See [Add a converter, format or engine](../how-to/extend.md). |
| A format or engine | A `Format` or engine object passed to `create_app` | Deployment code, not the core. See [Add a converter, format or engine](../how-to/extend.md). |

Everything in `resources/` and every extension is trusted: MTS runs only what the operator installed.

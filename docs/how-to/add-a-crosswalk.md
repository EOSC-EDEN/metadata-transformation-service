# Add a schema or crosswalk

Schemas and crosswalks are catalog data in `resources/`, not Python code: adding one needs no change
to the core or the API. A crosswalk runs XML to XML (see
[Why crosswalks run XML to XML](../explanation/xml-crosswalks.md)), so every schema it uses needs an
XML validation schema. To let clients send or receive another format, such as JSON, add
[converters](extend.md) as well.

## 1. Add the schema

Put the schema files under `resources/schemas/` and add an entry to `schemas` in
`resources/catalog.json`. Only `xml` is required; other formats are optional:

```json
{
  "id": "my-record-v1",
  "title": "My Record",
  "version": "1.0",
  "family": "my-record",
  "is_default": true,
  "formats": {
    "xml": "schemas/my-record.xsd",
    "json": "schemas/my-record.json"
  }
}
```

`family` groups the releases of one standard, such as DataCite 4.1 and 4.7. `title` names the family,
for example "DataCite": every release of a family has the same title, and different families have
different titles. The web interface shows "title version", such as "DataCite 4.7"; requests use the
`id`. Set `is_default: true` on exactly one release per family: clients preselect it. Adding a release
does not move the default.

## 2. Add the crosswalk

Add an XSLT stylesheet under `resources/crosswalks/` and an entry to `crosswalks`:

```json
{
  "id": "my-record-to-dc",
  "title": "Discovery export",
  "version": "1.0.0",
  "source_schema": "my-record-v1",
  "target_schema": "oai-dc",
  "path": "crosswalks/my-record-to-dc.xsl",
  "description": "Export my-record metadata for discovery.",
  "notes": ["Describe mapping coverage and assumptions here."]
}
```

The ID must be unique. There are no format fields and no engine field:

- MTS recognizes XSLT from the stylesheet's root element (`xsl:stylesheet` or `xsl:transform`), not
  from the file name, and runs it with SaxonC.
- Discovery computes the formats a crosswalk supports from the converters of its source and target
  schemas, so one entry serves XML and JSON clients.

`title` is a short name for people, such as "Discovery export"; crosswalks between the same two schemas
need different titles. Clients send the `id` as `crosswalk_id`, so don't change it once the crosswalk is
in use. `description` is a short text for choosing a crosswalk. `notes` describe mapping coverage and
limitations: they are returned by discovery and in `report.crosswalk.notes`, but are not warnings. Use
`xsl:message` for problems with a particular record; those end up in `report.warnings` and give the
status `success_with_warnings`.

### A second crosswalk between the same schemas

The only crosswalk between two schemas is their default, without `is_default` in the catalog. When you
add a second one, set `"is_default": true` on exactly one of them; MTS doesn't start until you do. The
default is what the web interface preselects. The API never picks a crosswalk by itself: a client
always sends `crosswalk_id` when the source and target schema differ, so adding a crosswalk changes
nothing for existing clients.

## 3. Restart and check

Restart MTS to load the catalog. With Docker Compose, `resources/` is mounted, so
`docker compose restart mts` is enough. MTS checks the catalog at start-up and does not start if it
finds a problem, such as a duplicate ID, a missing file or a stylesheet no engine accepts; the log
names the entry. Then check that the crosswalk is listed:

```bash
curl -s http://localhost:5000/api/v1/crosswalks | python3 -m json.tool
```

## 4. Add tests

Add a representative input and its expected output under `examples/`, and a test that transforms
the one into the other.

## Edit a crosswalk

Edit the stylesheet, raise `version` in its catalog entry and restart. The report names the crosswalk
ID and version, so clients can tell which mapping produced a record.

!!! warning "Trusted stylesheets only"
    MTS runs only stylesheets an operator has put in `resources/`. Users can write their own for an
    operator to register, but there is no upload: running untrusted stylesheets would need access
    control and isolated execution. Incoming DTDs and entities are rejected, but this is not a sandbox.

# DataCite 4.7 JSON is DataCite's own JSON, as strict as the XSD

MTS offers DataCite 4.7 as JSON in DataCite's own shape: the `attributes` of a DOI in the DataCite REST
API, which InvenioRDM also exports. Its JSON Schema accepts exactly what the 4.7 XSD accepts, nothing
stricter or looser, so a record gets the same verdict as JSON and as XML. The converters are
hand-written XSLT and go back to the same XML; XML that the JSON can't hold stops the conversion with a
message instead of being dropped.

We chose DataCite's shape because DataCite users and InvenioRDM repositories already have records in
it; a JSON form of our own would have no users outside MTS. We chose the XSD's strictness because the
XSD decides whether a record is valid DataCite, and a format that judges differently would make the
result depend on the format a client happens to send. The price: the JSON Schema accepts records that
DataCite's own tools would reject (a creator without a name, a `nameIdentifier` without a scheme),
because the XSD does. Rule checks on top of the schema (EDEN-185) can warn about those.

## Considered options

- **A JSON shape generated from the XSD**: no hand-written mapping. Not chosen: nobody outside MTS uses
  it, and the generated names don't match DataCite's JSON.
- **Invenio's JSON Schema as it is**: no work. Not chosen: it is stricter than the XSD in some places
  (unique list entries, a DOI pattern) and looser in others (it lacks the 4.6 and 4.7 values and some
  required attributes), so the same record could pass as XML and fail as JSON.
- **Keep what fits, drop the rest with a warning**: more XML records convert. Not chosen: a conversion
  that silently loses data can't claim to be lossless.

## Consequences

- A test checks, for every schema with a JSON and an XML form, that example records get the same
  verdict in both (`tests/test_schema_agreement.py`). A new such schema needs valid and invalid
  records there.
- InvenioRDM's deviations from DataCite's names (`valueURI`, `awardURI`, coordinates as text) are read
  with a warning and written in DataCite's form.
- Fields of the REST API only (`prefix`, `suffix`, `url`, `event`, `container`) are accepted and left
  out with a warning, so an InvenioRDM export works as it is.

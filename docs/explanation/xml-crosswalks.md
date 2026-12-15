# Why crosswalks run XML to XML

A **crosswalk** maps a record from one schema to another, for example DataCite to Dublin Core. A
**converter** changes the serialization format within one schema, for example DataCite XML to
DataCite JSON. In MTS every crosswalk reads XML and writes XML; any other format reaches it through
converters.

## One crosswalk per schema pair

If crosswalks read and wrote any format, each schema pair would need one per format combination:
DataCite to Dublin Core as XML → XML, XML → JSON, JSON → XML and JSON → JSON. Every mapping fix would
have to be made four times, and the copies would drift apart.

With XML as the fixed middle, a schema pair has one crosswalk, and each schema has one converter per
format. Adding JSON to a schema takes two converters, and from then on every crosswalk of that schema
serves JSON clients. The four DataCite 4.1 ↔ Dublin Core format combinations all use the same
crosswalk; the report names the converters that ran next to it.

The catalog entry of a crosswalk therefore has no format fields: discovery computes which formats a
crosswalk supports from the converters of its source and target schemas.

## Why XML

The bundled schemas are defined as XML (XSD), and XML has a standard transformation language: XSLT 3,
which MTS runs with SaxonC. XSLT 3 also reads and writes JSON, so converters are XSLT as well, and MTS
needs one engine. MTS recognizes a stylesheet from its root element, so the catalog needs no engine
field.

## What it costs

- A JSON → JSON transformation goes through XML twice. The report shows this:
  `serialization_transformation` is true even though input and output are both JSON.
- Every schema a crosswalk uses needs an XML form, with an XML schema to validate it.
- A converter can lose information the XML had, such as per-value language tags in flat Dublin Core
  JSON. MTS validates the crosswalk's XML output before the converter runs, and the converter reports
  what it dropped as a warning.

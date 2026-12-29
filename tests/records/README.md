# Example records for the JSON Schema/XSD agreement test

`tests/test_schema_agreement.py` checks that every schema with both a JSON and an XML form gives these
records the same verdict in both: a record in `valid/` passes its own schema and, converted, the other
format's schema; a record in `invalid/` fails both. Each such schema needs at least one record in each
folder. An invalid record holds a mistake that both formats can express (an unknown JSON key, for example,
has no XML form, so the JSON Schema alone catches it).

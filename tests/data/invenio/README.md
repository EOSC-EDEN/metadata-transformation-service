# Invenio's DataCite examples

Copied on 2026-12-28 from [inveniosoftware/datacite](https://github.com/inveniosoftware/datacite)
(commit `1d42b46`), under its Revised BSD License (`LICENSE` in this folder):

- `datacite-v4.5-full-example.json` and `.xml`: `tests/data/datacite-v4.5-full-example.*`

MTS's DataCite 4.7 JSON Schema (`resources/schemas/datacite-4.7/datacite.json`) is based on that
project's `datacite/schemas/datacite-v4.5.json`.

The JSON and the XML are not quite the same record: they differ in contributors, dates, rightsList and
subjects, and the DOI is written in another case. The tests compare only the properties in which they
agree.

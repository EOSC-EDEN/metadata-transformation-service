# Transform a record in the web interface

Transform a DataCite record to Dublin Core in the browser and see what the transformation kept,
changed and left out.

## 1. Transform a record

Open MTS in your browser: the web interface is at the root of the service.

![The web interface: schema and format choices, a text field and a file field.](img/web-interface-form.png)

Choose source schema **datacite-4.7** and target schema **oai-dc**, and upload a DataCite XML record,
for example
[`datacite-full-4.7.xml`](https://github.com/EOSC-EDEN/metadata-transformation-service/blob/main/examples/inputs/datacite-full-4.7.xml).
You can also paste the record as text instead, but not both: fill in either the text field or the
file. Choose **Transform**. MTS stores nothing.

## 2. Read the result

![The result: status Succeeded with warnings, the Dublin Core output and the Download button.](img/web-interface-result.png)

The status is **Succeeded with warnings**: the output is valid Dublin Core, but not everything in
the record could be carried over. **Download** saves the output.

## 3. See what was left out, and why

Open **Report details** and look at **Field mappings**. Each row is a field from your record, with
what happened to it:

| Outcome | Meaning |
|---|---|
| `mapped` | Copied to the target field. |
| `normalized` | Copied, but the target field was chosen or merged by a rule. |
| `flattened` | Kept as text in a broader field, e.g. coordinates or funding written into a description. |
| `omitted` | Not in the output. **Reason** says why. |

DataCite is much richer than Simple Dublin Core, which has only 15 plain fields and no qualifiers.
Most omissions are details Dublin Core has no place for, for example:

| DataCite field | Reason in the report |
|---|---|
| `contributors/contributor/@contributorType` | Simple DC records contributor names without a role. |
| `titles/title/@titleType` | Simple DC titles carry no subtitle, translation or alternative-title qualifier. |
| `creators/creator/nameIdentifier` (e.g. ORCID) | Simple DC has no field linking an authority identifier to this agent. |
| `relatedIdentifiers/relatedIdentifier/@relationType` | A generic relation loses its predicate and direction. |

The name, title or identifier itself is kept; what goes is the qualifier. If you need those details,
keep the original record next to the Dublin Core version. **Count** shows how often a field occurred.

If a transformation **fails**, the error shows where: for example `source_validation` means the
record doesn't match the source schema, with the validator's message and line number.

The web interface shows what the [REST API](../reference/rest-api.md) returns; to transform many
records, use the API.

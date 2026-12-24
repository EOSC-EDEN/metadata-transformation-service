# Transform a record in the web interface

Transform a DataCite record to Dublin Core in the browser and see what the transformation kept,
changed and left out.

## 1. Transform a record

Open MTS in your browser: the web interface is at the root of the service.

![The web interface: Service info open with what can be transformed into what, then the schema and format choices and the crosswalk that will run.](img/web-interface-form.png)

**Service info** shows what this instance offers: the size limits and a table of what can be
transformed into what. Rows are the schema of your record, columns the schema you want; a cell names the
crosswalk. Grey cells are the same schema, where MTS only converts the format or validates.

Choose source schema **DataCite 4.7** and target schema **Simple Dublin Core 2.0**. Under the choices
MTS shows the crosswalk it will run, **Discovery export**, with a description. If an instance has more
than one crosswalk between the two schemas, you choose one; the default is preselected. The form
only offers what works: a target schema appears only if a crosswalk reaches it, and a format that the
chosen schemas and crosswalk can't handle is greyed out. Upload a
DataCite XML record,
for example
[`datacite-full-4.7.xml`](https://github.com/EOSC-EDEN/metadata-transformation-service/blob/main/examples/inputs/datacite-full-4.7.xml).
You can also paste the record as text instead, but not both: fill in either the text field or the
file. Choose **Transform**. MTS stores nothing.

## 2. Read the result

![The result: status Succeeded with warnings, the field totals, the Dublin Core output and the Download button.](img/web-interface-result.png)

The status is **Succeeded with warnings**: the output is valid Dublin Core, but not everything in
the record could be carried over. The line above the output counts the source fields per outcome,
for example 27 mapped and 66 omitted; "unsupported" is not checked yet. **Download** saves the output.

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

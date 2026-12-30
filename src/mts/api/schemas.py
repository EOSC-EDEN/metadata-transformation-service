"""Request and response models of the HTTP API; mts.core does not use them."""

from typing import Annotated, Any, Literal

from fastapi import UploadFile
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]

FORMAT_HELP = (
    "ID of a serialization format, e.g. xml or json. Formats per crosswalk are "
    "listed at /api/v1/crosswalks, direct format changes at /api/v1/converters."
)

# The record of examples/inputs/datacite.xml (examples/ is not in the image).
EXAMPLE_RECORD = """\
<resource xmlns="http://datacite.org/schema/kernel-4">
  <identifier identifierType="DOI">10.1234/mts-example</identifier>
  <creators>
    <creator><creatorName>Wijngaarden, Marcella</creatorName></creator>
  </creators>
  <titles><title xml:lang="en">Example research dataset</title></titles>
  <publisher>Example Research Institute</publisher>
  <publicationYear>2026</publicationYear>
  <resourceType resourceTypeGeneral="Dataset">Dataset</resourceType>
</resource>
"""


class TransformOptions(BaseModel):
    """What to transform from and to; shared by the JSON and upload operations."""

    model_config = ConfigDict(extra="forbid")

    source_schema: NonEmptyStr = Field(
        description=(
            "ID of the schema the record follows, e.g. datacite-4.1 "
            "(see /api/v1/schemas)."
        ),
        examples=["datacite-4.1"],
    )
    target_schema: NonEmptyStr = Field(
        description="ID of the schema to transform to, e.g. oai-dc.",
        examples=["oai-dc"],
    )
    input_format: NonEmptyStr = Field(
        "xml",
        description=FORMAT_HELP,
    )
    output_format: NonEmptyStr = Field(
        "xml",
        description=FORMAT_HELP,
    )
    crosswalk_id: NonEmptyStr | None = Field(
        None,
        description=(
            "ID of the crosswalk to run (see /api/v1/crosswalks). Required when "
            "source_schema and target_schema differ; leave it out when they're the "
            "same."
        ),
        examples=["datacite-to-dc"],
    )


class TransformBody(TransformOptions):
    """JSON request: the options plus the metadata record as text."""

    metadata: NonEmptyStr = Field(
        description="The metadata record as text (XML or JSON).",
        examples=[EXAMPLE_RECORD],
    )


class UploadForm(TransformOptions):
    """Multipart request: the options as form fields plus the metadata file."""

    file: UploadFile = Field(description="The metadata record as a UTF-8 file.")


class SchemaIdentity(BaseModel):
    id: str = Field(examples=["datacite-4.1"])
    family: str = Field(examples=["datacite"])
    version: str = Field(examples=["4.1"])


class FieldMapping(BaseModel):
    """How one source field was handled by the crosswalk."""

    model_config = ConfigDict(extra="allow")  # never drop what a crosswalk reports

    source: str = Field(examples=["creators/creator/creatorName"])
    target: str | None = Field(examples=["dc:creator"])
    outcome: Literal["mapped", "normalized", "flattened", "omitted"]
    count: int = Field(examples=[1])
    reason: str = Field(examples=["Copied the field value."])


class FieldSummary(BaseModel):
    """Number of source fields per outcome, counted from field_mappings."""

    mapped: int = Field(examples=[27])
    normalized: int = Field(examples=[2])
    flattened: int = Field(examples=[18])
    omitted: int = Field(examples=[66])
    unsupported: int | None = Field(
        description=(
            "Not implemented yet: always null. MTS doesn't detect source fields "
            "that a crosswalk doesn't recognise."
        ),
        examples=[None],
    )


class OperationRef(BaseModel):
    """A crosswalk or converter that ran, without server paths."""

    id: str = Field(examples=["datacite-to-dc"])
    version: str = Field(examples=["2.0.0"])
    source: str = Field(examples=["local"])
    notes: list[str] = Field(description="Mapping details and limitations.")


class Conversion(OperationRef):
    """A converter that ran, and whether it converted the input or the output."""

    stage: str = Field(examples=["output_conversion"])


class Step(BaseModel):
    """One processing stage and its outcome."""

    stage: str = Field(examples=["source_validation"])
    status: Literal["passed", "failed"]
    crosswalk_id: str | None = Field(None, description="Only on crosswalk_selection.")
    operation_id: str | None = Field(
        None, description="The crosswalk or converter that ran in this stage."
    )


class TransformationReport(BaseModel):
    """What happened during a transformation."""

    status: Literal["success", "success_with_warnings"]
    crosswalk: OperationRef | None = Field(
        description="The crosswalk that ran, or null if none was needed."
    )
    conversions: list[Conversion] = Field(description="Converters that ran.")
    schema_transformation: bool = Field(description="True if the schema changed.")
    serialization_transformation: bool = Field(
        description="True if any converter ran, including internal conversions."
    )
    source_schema: SchemaIdentity
    target_schema: SchemaIdentity
    field_mappings: list[FieldMapping] = Field(
        description="Per-field outcome of the crosswalk, before output conversion."
    )
    field_summary: FieldSummary = Field(
        description="Number of source fields per outcome in field_mappings."
    )
    steps: list[Step]
    warnings: list[str] = Field(
        examples=[["Crosswalk flattened or omitted source fields. See field_mappings."]]
    )


class TransformResponse(BaseModel):
    metadata: str = Field(
        description="The transformed record, serialized as text (also JSON)."
    )
    media_type: str = Field(
        description="Media type registered for the output format.",
        examples=["application/xml"],
    )
    report: TransformationReport


class ErrorDetail(BaseModel):
    field: str = Field(examples=["source_schema"])
    message: str = Field(examples=["Field required"])
    type: str = Field(examples=["missing"])


class Error(BaseModel):
    code: str = Field(
        description=(
            "Stable code, e.g. invalid_request, validation_failed, or the HTTP "
            "status for transport errors."
        ),
        examples=["no_converter"],
    )
    message: str = Field(examples=["No converter for oai-dc: xml -> yaml"])
    stage: str | None = Field(
        None,
        description="Where a transformation failed.",
        examples=["conversion_selection"],
    )
    details: list[ErrorDetail] | None = Field(
        None, description="Invalid request fields."
    )


class FailedReport(BaseModel):
    status: Literal["failed"]
    steps: list[Step]


class ErrorResponse(BaseModel):
    error: Error
    report: FailedReport


class Health(BaseModel):
    status: Literal["ok"]


class SchemaInfo(SchemaIdentity):
    title: str = Field(
        description="Name of the schema family, the same for each release.",
        examples=["DataCite"],
    )
    is_default: bool = Field(
        description=(
            "The release of its family that clients preselect, as the web interface "
            "does. Requests always name a schema id; the API doesn't use it."
        )
    )
    formats: list[str]


class SchemasResponse(BaseModel):
    schemas: list[SchemaInfo]


class CrosswalkInfo(BaseModel):
    id: str
    version: str
    title: str = Field(
        description="Short name, different for crosswalks between the same schemas.",
        examples=["Discovery export"],
    )
    source_schema: str
    target_schema: str
    description: str = Field(
        description="Short guidance for choosing. Empty when not set."
    )
    notes: list[str] = Field(description="Mapping details and limitations.")
    is_default: bool = Field(
        description=(
            "The crosswalk the web interface preselects for these schemas. "
            "The API doesn't use it: send crosswalk_id."
        )
    )
    supported_input_formats: list[str]
    supported_output_formats: list[str]


class CrosswalksResponse(BaseModel):
    crosswalks: list[CrosswalkInfo]


class ConvertersResponse(BaseModel):
    converters: list[dict[str, Any]] = Field(
        description=(
            "Converters: id, version, schema, input_format, output_format, notes."
        )
    )


class Capabilities(BaseModel):
    max_metadata_bytes: int
    max_request_bytes: int
    input_methods: list[Literal["text", "upload"]] = Field(
        description=(
            "How a record can be sent: text (JSON body of POST /api/v1/transform) "
            "and upload (a file to POST /api/v1/transform/upload)."
        )
    )

    input_formats: list[str]
    output_formats: list[str]
    media_types: dict[str, str]
    schemas: list[SchemaInfo] = Field(
        description="The same list as GET /api/v1/schemas."
    )
    crosswalks: list[CrosswalkInfo] = Field(
        description="The same list as GET /api/v1/crosswalks."
    )

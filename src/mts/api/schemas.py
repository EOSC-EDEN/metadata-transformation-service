"""Request and response models of the HTTP API; mts.core does not use them."""

from typing import Annotated

from fastapi import UploadFile
from pydantic import BaseModel, ConfigDict, StringConstraints

NonEmptyStr = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]


class TransformOptions(BaseModel):
    """What to transform from and to; shared by the JSON and upload operations."""

    model_config = ConfigDict(extra="forbid")

    source_schema: NonEmptyStr
    target_schema: NonEmptyStr
    input_format: NonEmptyStr = "xml"
    output_format: NonEmptyStr = "xml"
    crosswalk_id: NonEmptyStr | None = None


class TransformBody(TransformOptions):
    """JSON request: the options plus the metadata record as text."""

    metadata: NonEmptyStr


class UploadForm(TransformOptions):
    """Multipart request: the options as form fields plus the metadata file."""

    file: UploadFile

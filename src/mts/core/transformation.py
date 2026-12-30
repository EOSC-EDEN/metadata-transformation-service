"""Validate, optionally convert, map schemas, and convert to the requested output."""

import json

from .catalog import Catalog
from .engines.xslt import XsltEngine
from .exceptions import TransformationError
from .formats import default_formats
from .models import TransformationResult
from .validation import Validator

# How a crosswalk can report a source field, in glossary order (flattened is a kind of
# normalized). Unsupported fields aren't detected yet, so they're not an outcome here.
FIELD_OUTCOMES = ("mapped", "normalized", "flattened", "omitted")


def field_summary(field_mappings: list[dict]) -> dict[str, int | None]:
    """Number of source fields per outcome; unsupported is None (not detected yet)."""
    counts = dict.fromkeys(FIELD_OUTCOMES, 0)
    for row in field_mappings:
        counts[row["outcome"]] += 1
    return {**counts, "unsupported": None}


class TransformationService:
    """One schema crosswalk, with at most one conversion on either side."""

    def __init__(self, config, *, formats=None, engines=None):
        self.config = config
        self.catalog = Catalog(config.resource_path)
        self.formats = default_formats() if formats is None else dict(formats)
        self.validator = Validator(self.catalog, self.formats)
        self.engines = [XsltEngine()] if engines is None else list(engines)
        self.operation_engines = {}
        for operation in self.catalog.crosswalks + self.catalog.converters:
            matches = [
                engine for engine in self.engines if engine.accepts(operation.path)
            ]
            if len(matches) != 1:
                raise ValueError(f"Cannot infer engine for {operation.id}")
            if operation.input_format not in matches[0].input_formats:
                raise ValueError(
                    f"Engine cannot read {operation.input_format} for {operation.id}"
                )
            self.operation_engines[operation.id] = matches[0]

    def capabilities(self):
        """What this instance offers: limits, input methods, schemas, formats,
        and crosswalks.
        """

        formats = sorted(
            {
                fmt
                for schema in self.catalog.schemas.values()
                for fmt in schema["formats"]
            }
        )
        return {
            "max_metadata_bytes": self.config.max_metadata_bytes,
            "max_request_bytes": self.config.max_request_bytes,
            "input_methods": ["text", "upload"],
            "input_formats": formats,
            "output_formats": formats,
            "media_types": {name: fmt.media_type for name, fmt in self.formats.items()},
            "schemas": self.catalog.schema_list(),
            "crosswalks": self.catalog.crosswalk_list(),
        }

    @staticmethod
    def _identity(operation):
        """Public provenance without exposing server filesystem paths."""
        return {
            "id": operation.id,
            "version": operation.version,
            "source": "local",
            "notes": list(operation.notes),
        }

    def _execute(self, operation, content, stage, steps, warnings, field_mappings):
        """Execute either kind of resource and attach the actual failing stage."""
        try:
            output, messages = self.operation_engines[operation.id].transform(
                content, operation
            )
        except TransformationError as exc:
            exc.stage = stage
            raise
        for message in messages:
            if stage != "transformation" or not message.startswith(
                "MTS_FIELD_MAPPINGS "
            ):
                warnings.append(message)
                continue
            try:
                entries = json.loads(message.removeprefix("MTS_FIELD_MAPPINGS "))
                if not isinstance(entries, list) or not all(
                    isinstance(row, dict)
                    and isinstance(row.get("source"), str)
                    and isinstance(row.get("target"), str | type(None))
                    and row.get("outcome") in FIELD_OUTCOMES
                    and isinstance(row.get("reason"), str)
                    and type(row.get("count")) is int
                    and row["count"] > 0
                    for row in entries
                ):
                    raise ValueError("Invalid field mapping entries")
            except ValueError as exc:
                raise TransformationError(
                    "execution_failed", "Invalid crosswalk field report", stage=stage
                ) from exc
            field_mappings.extend(entries)
            if any(row["outcome"] in ("flattened", "omitted") for row in entries):
                warnings.append(
                    "Crosswalk flattened or omitted source fields. See field_mappings."
                )
        steps.append({"stage": stage, "status": "passed", "operation_id": operation.id})
        return output

    def transform(self, request):
        """Return validated output using an independently selected schema mapping."""
        steps, warnings, conversions = [], [], []
        field_mappings = []
        crosswalk = None
        try:
            if not isinstance(request.metadata, str) or not request.metadata.strip():
                raise TransformationError(
                    "invalid_request", "metadata must be nonempty text"
                )
            if len(request.metadata.encode("utf-8")) > self.config.max_metadata_bytes:
                raise TransformationError(
                    "metadata_too_large", "Metadata exceeds configured limit"
                )
            self.catalog.validate_request(request)
            self.validator.validate(
                request.metadata,
                request.source_schema,
                request.input_format,
                "source_validation",
            )
            steps.append({"stage": "source_validation", "status": "passed"})

            # Resolve both optional conversions before executing anything.
            if request.source_schema != request.target_schema or request.crosswalk_id:
                crosswalk = self.catalog.select(request)
                before = self.catalog.converter(
                    request.source_schema, request.input_format, crosswalk.input_format
                )
                after = self.catalog.converter(
                    request.target_schema,
                    crosswalk.output_format,
                    request.output_format,
                )
                steps.append(
                    {
                        "stage": "crosswalk_selection",
                        "status": "passed",
                        "crosswalk_id": crosswalk.id,
                    }
                )
            else:
                # Same schema: direct conversion, or a validated pass-through.
                before = None
                after = self.catalog.converter(
                    request.source_schema, request.input_format, request.output_format
                )

            output = request.metadata
            if before:
                output = self._execute(
                    before, output, "input_conversion", steps, warnings, field_mappings
                )
                conversions.append(
                    {**self._identity(before), "stage": "input_conversion"}
                )
                self.validator.validate(
                    output,
                    before.schema,
                    before.output_format,
                    "input_conversion_validation",
                )
                steps.append(
                    {"stage": "input_conversion_validation", "status": "passed"}
                )
            if crosswalk:
                output = self._execute(
                    crosswalk, output, "transformation", steps, warnings, field_mappings
                )
                # Validate the native output before a converter can hide an error.
                if after:
                    self.validator.validate(
                        output,
                        request.target_schema,
                        crosswalk.output_format,
                        "native_target_validation",
                    )
                    steps.append(
                        {"stage": "native_target_validation", "status": "passed"}
                    )
            if after:
                output = self._execute(
                    after, output, "output_conversion", steps, warnings, field_mappings
                )
                conversions.append(
                    {**self._identity(after), "stage": "output_conversion"}
                )
            self.validator.validate(
                output,
                request.target_schema,
                request.output_format,
                "target_validation",
            )
            steps.append({"stage": "target_validation", "status": "passed"})
        except TransformationError as exc:
            exc.steps = steps + [{"stage": exc.stage, "status": "failed"}]
            raise
        return TransformationResult(
            metadata=output,
            media_type=self.formats[request.output_format].media_type,
            report={
                "status": "success_with_warnings" if warnings else "success",
                "crosswalk": self._identity(crosswalk) if crosswalk else None,
                "conversions": conversions,
                "schema_transformation": request.source_schema != request.target_schema,
                "serialization_transformation": bool(conversions),
                "source_schema": self.catalog.schema_identity(request.source_schema),
                "target_schema": self.catalog.schema_identity(request.target_schema),
                "field_mappings": field_mappings,
                "field_summary": field_summary(field_mappings),
                "steps": steps,
                "warnings": warnings,
            },
        )

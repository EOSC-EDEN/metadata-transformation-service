"""Local catalog discovery and deterministic crosswalk selection."""

import json
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

from .exceptions import TransformationError
from .models import Converter, Crosswalk


class Catalog:
    """Load trusted operator resources; never accept a client-supplied file path."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        data = json.loads((self.root / "catalog.json").read_text())
        self.schemas = {item["id"]: item for item in data["schemas"]}
        if len(self.schemas) != len(data["schemas"]):
            raise ValueError("Duplicate schema IDs")
        self._configure_schema_families()
        self.crosswalks = []
        pairs = Counter(
            (c["source_schema"], c["target_schema"]) for c in data["crosswalks"]
        )

        for entry in data["crosswalks"]:
            item = dict(entry)
            item["path"] = self.local_path(item["path"])
            item["notes"] = tuple(item.get("notes", []))

            pair = (item["source_schema"], item["target_schema"])

            # The only crosswalk (pair==1) between two schemas is their default.
            item.setdefault("is_default", pairs[pair] == 1)
            if not isinstance(item["is_default"], bool):
                raise ValueError(f"Invalid is_default for {item['id']}")

            crosswalk = Crosswalk(**item)
            for schema_id, fmt in [
                (crosswalk.source_schema, crosswalk.input_format),
                (crosswalk.target_schema, crosswalk.output_format),
            ]:
                if fmt not in self.schemas[schema_id]["formats"]:
                    raise ValueError(f"Unknown representation: {schema_id}/{fmt}")
            self.crosswalks.append(crosswalk)
        if len({c.id for c in self.crosswalks}) != len(self.crosswalks):
            raise ValueError("Crosswalk IDs must be unique, including across versions")

        titles = [(c.source_schema, c.target_schema, c.title) for c in self.crosswalks]
        if not all(c.title.strip() for c in self.crosswalks):
            raise ValueError("Every crosswalk needs a title")
        if len(set(titles)) != len(titles):
            raise ValueError(
                "Crosswalks between the same schemas need different titles"
            )

        for source, target in pairs:
            if sum(c.is_default for c in self.crosswalks_between(source, target)) != 1:
                raise ValueError(
                    f"Choose exactly one default crosswalk for {source} -> {target}"
                )

        self.converters = []
        for entry in data.get("converters", []):
            item = dict(entry)
            item["path"] = self.local_path(item["path"])
            item["notes"] = tuple(item.get("notes", []))
            converter = Converter(**item)
            for fmt in (converter.input_format, converter.output_format):
                if fmt not in self.schemas[converter.schema]["formats"]:
                    raise ValueError(f"Unknown converter representation: {fmt}")
            self.converters.append(converter)
        keys = [(c.schema, c.input_format, c.output_format) for c in self.converters]
        if len(set(keys)) != len(keys):
            raise ValueError("Configure one converter per schema/format pair")
        ids = [c.id for c in self.crosswalks + self.converters]
        if len(set(ids)) != len(ids):
            raise ValueError("Crosswalk and converter IDs must be unique")

    def _configure_schema_families(self):
        """Keep legacy IDs independent unless the catalog groups them explicitly."""
        families = defaultdict(list)
        for schema in self.schemas.values():
            family = schema.setdefault("family", schema["id"])
            if not isinstance(family, str) or not family.strip():
                raise ValueError("Schema family must be a nonempty string")

            title = schema.get("title")
            if not isinstance(title, str) or not title.strip():
                raise ValueError(f"Schema {schema['id']} needs a title")
            families[family].append(schema)
        # The title names the family, so its releases share it and families differ.
        family_titles = {f: {s["title"] for s in r} for f, r in families.items()}
        if any(len(titles) != 1 for titles in family_titles.values()):
            raise ValueError("Releases of one schema family need the same title")
        if len({t for titles in family_titles.values() for t in titles}) != len(
            families
        ):
            raise ValueError("Schema families need different titles")
        for family, releases in families.items():
            if len({s["version"] for s in releases}) != len(releases):
                raise ValueError(f"Duplicate version in schema family {family}")
            for release in releases:
                if not isinstance(
                    release.setdefault("is_default", len(releases) == 1), bool
                ):
                    raise ValueError(f"Invalid is_default for {release['id']}")
            if sum(s["is_default"] for s in releases) != 1:
                raise ValueError(
                    f"Choose exactly one default for schema family {family}"
                )

    def schema_identity(self, schema_id):
        """Public release information independent of the current default."""
        schema = self.schemas[schema_id]
        return {key: schema[key] for key in ("id", "family", "version")}

    def schema_list(self):
        """Every schema with its release, title, default flag and formats, in order."""
        return [
            {
                **self.schema_identity(schema["id"]),
                "title": schema["title"],
                "is_default": schema["is_default"],
                "formats": list(schema["formats"]),
            }
            for schema in self.schemas.values()
        ]

    def crosswalk_list(self):
        """Every crosswalk with its formats, without server paths, in catalog order."""
        items = []
        for crosswalk in self.crosswalks:
            item = asdict(crosswalk)
            del item["path"]
            item.update(self.supported_formats(crosswalk))
            items.append(item)
        return items

    def local_path(self, filename):
        """Resolve an existing resource beneath the configured root."""
        path = (self.root / filename).resolve()
        if not path.is_relative_to(self.root) or not path.is_file():
            raise ValueError(f"Invalid resource path: {filename}")
        return path

    def validate_request(self, request):
        """Check declared schema representations before selecting operations."""
        for schema_id, fmt in [
            (request.source_schema, request.input_format),
            (request.target_schema, request.output_format),
        ]:
            if schema_id not in self.schemas:
                raise TransformationError(
                    "unknown_schema", f"Unknown schema: {schema_id}"
                )
            if fmt not in self.schemas[schema_id]["formats"]:
                raise TransformationError(
                    "unsupported_format", f"Unsupported: {schema_id}/{fmt}"
                )

    def select(self, request):
        """The crosswalk the request names, if it runs between its schemas.

        MTS never picks one by itself, even when there is only one: a client that
        names its crosswalk keeps getting the same result when one is added.
        """
        self.validate_request(request)
        if request.crosswalk_id is None:
            raise TransformationError(
                "invalid_request",
                "crosswalk_id is required when the source and target schema differ"
                " (see /api/v1/crosswalks)",
            )
        for crosswalk in self.crosswalks_between(
            request.source_schema, request.target_schema
        ):
            if crosswalk.id == request.crosswalk_id:
                return crosswalk
        raise TransformationError("no_crosswalk", "No matching crosswalk")

    def converter(self, schema, input_format, output_format):
        """Find one direct conversion; equal formats require no operation."""
        if input_format == output_format:
            return None
        for converter in self.converters:
            if (converter.schema, converter.input_format, converter.output_format) == (
                schema,
                input_format,
                output_format,
            ):
                return converter
        raise TransformationError(
            "no_converter",
            f"No converter for {schema}: {input_format} -> {output_format}",
            stage="conversion_selection",
        )

    def target_schemas(self, source):
        """The source itself (converters only) and every schema a crosswalk reaches."""
        reachable = {
            c.target_schema for c in self.crosswalks if c.source_schema == source
        }
        return [s for s in sorted(self.schemas) if s == source or s in reachable]

    def crosswalks_between(self, source, target):
        """The crosswalks from source to target, in catalog order."""
        return [
            c
            for c in self.crosswalks
            if (c.source_schema, c.target_schema) == (source, target)
        ]

    def input_formats(self, source, target, crosswalk_id=None):
        """Input formats a transformation from source to target can start from."""
        if source == target:
            return sorted(self.schemas.get(source, {}).get("formats", []))
        return self._crosswalk_formats(source, target, crosswalk_id, "input")

    def output_formats(self, source, target, input_format, crosswalk_id=None):
        """Output formats reachable from input_format.

        Same schema: the input itself (validated pass-through) and what one direct
        converter makes of it. Otherwise the crosswalk's output side, which doesn't
        depend on the input format.
        """
        if source == target:
            if input_format not in self.schemas.get(source, {}).get("formats", []):
                return []
            converted = {
                c.output_format
                for c in self.converters
                if (c.schema, c.input_format) == (source, input_format)
            }
            return sorted({input_format} | converted)
        return self._crosswalk_formats(source, target, crosswalk_id, "output")

    def _crosswalk_formats(self, source, target, crosswalk_id, side):
        formats = set()
        for crosswalk in self.crosswalks_between(source, target):
            if crosswalk_id in (None, crosswalk.id):
                formats.update(
                    self.supported_formats(crosswalk)[f"supported_{side}_formats"]
                )
        return sorted(formats)

    def supported_formats(self, crosswalk):
        """Derive client formats from schema representations and direct converters."""
        source_formats = self.schemas[crosswalk.source_schema]["formats"]
        target_formats = self.schemas[crosswalk.target_schema]["formats"]
        inputs = {"xml"}
        outputs = {"xml"}
        for converter in self.converters:
            if (
                converter.schema == crosswalk.source_schema
                and converter.output_format == "xml"
            ):
                inputs.add(converter.input_format)
            if (
                converter.schema == crosswalk.target_schema
                and converter.input_format == "xml"
            ):
                outputs.add(converter.output_format)
        return {
            "supported_input_formats": sorted(inputs.intersection(source_formats)),
            "supported_output_formats": sorted(outputs.intersection(target_formats)),
        }

"""Application settings; the core has no dependency on the web framework."""

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_DOCS_URL = "https://eosc-eden.github.io/metadata-transformation-service/"
DEFAULT_FOOTER_TEXT = "This project has received support from the EOSC EU Node"


@dataclass(frozen=True)
class Config:
    """Operator settings. Paths are relative to the working directory by default."""

    resource_path: Path = Path("resources")
    max_metadata_bytes: int = 1_000_000
    max_request_bytes: int = 2_000_000
    docs_url: str = DEFAULT_DOCS_URL
    docs_dir: Path | None = None
    footer_text: str = DEFAULT_FOOTER_TEXT

    @classmethod
    def from_env(cls):
        """Read optional deployment overrides without mutating module globals."""
        return cls(
            resource_path=Path(os.getenv("MTS_RESOURCE_PATH", "resources")),
            max_metadata_bytes=int(os.getenv("MTS_MAX_METADATA_BYTES", "1000000")),
            max_request_bytes=int(os.getenv("MTS_MAX_REQUEST_BYTES", "2000000")),
            docs_url=os.getenv("MTS_DOCS_URL") or DEFAULT_DOCS_URL,
            docs_dir=Path(d) if (d := os.getenv("MTS_DOCS_DIR")) else None,
            footer_text=os.getenv("MTS_FOOTER_TEXT", DEFAULT_FOOTER_TEXT),
        )

    def __post_init__(self):
        if self.max_metadata_bytes <= 0 or self.max_request_bytes <= 0:
            raise ValueError("Size limits must be positive")

# Use the core from Python

The core, `mts.core`, does not depend on the web framework: you can transform records in your own
Python code without running the service. Install the package without extras (see
[Install](install.md)) and point it at a resource directory:

```python
from pathlib import Path

from mts.config import Config
from mts.core.models import TransformationRequest
from mts.core.transformation import TransformationService

service = TransformationService(Config(resource_path=Path("resources")))
result = service.transform(
    TransformationRequest(
        metadata=Path("examples/inputs/datacite.xml").read_text(),
        source_schema="datacite-4.1",
        target_schema="oai-dc",
        crosswalk_id="datacite-to-dc",
    )
)
print(result.metadata)
print(result.report)
```

`result.report` has the same content as `report` in the [REST API response](../reference/rest-api.md#responses).
`TransformationRequest` also takes `input_format` and `output_format`, as the API does. As in the
API, `crosswalk_id` is required when the source and target schema differ. A failed transformation raises `mts.core.exceptions.TransformationError`, with a `code`, a
`stage` and the `steps` that ran.

Create the service once and reuse it: it loads and checks the catalog when it is created.
`Config.from_env()` reads the settings from the [environment variables](../reference/configuration.md)
instead.

`examples/transform.py` runs the bundled examples, including every combination in
`examples/combinations.json`, and writes the results to `examples/outputs/`:

```bash
python examples/transform.py
```

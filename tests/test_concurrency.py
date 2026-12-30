"""Transformations running at the same time in one process give correct results."""

import threading
from concurrent.futures import ThreadPoolExecutor

from conftest import ROOT


def test_concurrent_transformations(client, monkeypatch):
    xml = (ROOT / "examples/inputs/datacite-full-4.7.xml").read_text()
    body = {
        "source_schema": "datacite-4.7",
        "target_schema": "oai-dc",
        "crosswalk_id": "datacite-4.7-to-dc",
        "metadata": xml,
    }
    expected = client.post("/api/v1/transform", json=body).json()["metadata"]

    # Count transformations in progress, to show they really overlap.
    service = client.app.state.service
    transform = service.transform
    lock = threading.Lock()
    running = peak = 0

    def counting_transform(request):
        nonlocal running, peak
        with lock:
            running += 1
            peak = max(peak, running)
        try:
            return transform(request)
        finally:
            with lock:
                running -= 1

    monkeypatch.setattr(service, "transform", counting_transform)

    with ThreadPoolExecutor(max_workers=10) as pool:
        responses = list(
            pool.map(lambda _: client.post("/api/v1/transform", json=body), range(100))
        )

    assert [r.status_code for r in responses] == [200] * 100
    assert all(r.json()["metadata"] == expected for r in responses)
    assert peak > 1, "transformations did not overlap, so concurrency was not tested"

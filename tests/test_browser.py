"""Browser checks of the web interface layout (optional: needs the dev-ui extra).

Uses the pytest-playwright plugin and is skipped unless it is installed. Install a
browser once with ``uv run --extra dev-ui playwright install --only-shell chromium``.
Watch the tests with ``--headed --slowmo 300`` (needs full Chromium).
"""

import socket
import threading
import time

import pytest

pytest.importorskip("pytest_playwright")
uvicorn = pytest.importorskip("uvicorn")

from conftest import ROOT  # noqa: E402

from mts.api import create_app  # noqa: E402
from mts.config import Config  # noqa: E402

PHONE, TABLET, DESKTOP = 360, 768, 1440
HEIGHT = 800


@pytest.fixture(scope="session")
def live_server():
    """A real MTS server on a free local port, for the whole test session."""
    config = Config(resource_path=ROOT / "resources")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(
        uvicorn.Config(create_app(config), port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        assert thread.is_alive(), "the server stopped while starting"
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join()


@pytest.fixture(scope="session")
def base_url(live_server):
    """Overrides pytest-base-url's fixture, so page.goto("/") opens MTS."""
    return live_server


def open_at(page, width):
    page.set_viewport_size({"width": width, "height": HEIGHT})
    page.goto("/")
    return page


def no_sideways_scroll(page):
    return page.evaluate(
        "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )


def transform_full_datacite(page):
    page.select_option("select[name=source_schema]", "datacite-4.7")
    # htmx swaps in the target list for the new source; only that list has datacite-4.7.
    page.wait_for_selector(
        "#target-schema option[value='datacite-4.7']", state="attached"
    )
    page.select_option("select[name=target_schema]", "oai-dc")
    page.set_input_files(
        "input[name=file]", ROOT / "examples/inputs/datacite-full-4.7.xml"
    )
    page.click("button[type=submit]")
    page.wait_for_selector(".field-summary")


@pytest.mark.parametrize("width", [PHONE, TABLET, DESKTOP])
def test_no_sideways_scrolling(page, width):
    open_at(page, width)
    assert no_sideways_scroll(page)
    transform_full_datacite(page)
    assert no_sideways_scroll(page)


def test_header_stays_in_view(page):
    open_at(page, PHONE)
    transform_full_datacite(page)
    page.mouse.wheel(0, 3000)
    page.wait_for_function("window.scrollY > 0")
    assert page.locator("header").bounding_box()["y"] == 0


def test_footer_at_the_end_on_phones(page):
    open_at(page, PHONE)
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    assert page.locator("footer").is_visible()


def test_footer_always_in_view_from_tablet_width(page):
    open_at(page, TABLET)
    footer = page.locator("footer").bounding_box()
    assert footer["y"] + footer["height"] <= HEIGHT


def test_chosen_file_name_is_shown(page):
    open_at(page, DESKTOP)
    page.set_input_files("input[name=file]", ROOT / "examples/inputs/datacite.xml")
    assert page.locator(".dropzone output").text_content() == "datacite.xml"


def test_box_is_highlighted_while_a_file_is_dragged_over(page):
    open_at(page, DESKTOP)
    box, upload = page.locator(".dropzone"), page.locator("input[name=file]")
    upload.dispatch_event("dragenter")
    assert "dragover" in box.get_attribute("class")
    upload.dispatch_event("dragleave")
    assert "dragover" not in box.get_attribute("class")


def test_totals_are_above_the_output(page):
    open_at(page, DESKTOP)
    transform_full_datacite(page)
    totals = page.locator(".field-summary").bounding_box()
    output = page.locator(".preview-header").bounding_box()
    assert totals["y"] < output["y"]

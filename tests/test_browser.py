"""Browser checks of the web interface layout (optional: needs the dev-ui extra).

Uses the pytest-playwright plugin and is skipped unless it is installed. Install a
browser once with ``uv run --extra dev-ui playwright install --only-shell chromium``.
Watch the tests with ``--headed --slowmo 300`` (needs full Chromium).
"""

import socket
import threading
import time
from dataclasses import replace

import pytest

pytest.importorskip("pytest_playwright")
from playwright.sync_api import expect  # noqa: E402

uvicorn = pytest.importorskip("uvicorn")

from conftest import ROOT  # noqa: E402

from mts.api import create_app  # noqa: E402
from mts.config import Config  # noqa: E402

PHONE, TABLET, DESKTOP = 360, 768, 1440
HEIGHT = 800


@pytest.fixture(scope="session")
def live_app():
    """The app the server runs; tests can change its catalog while it runs."""
    return create_app(Config(resource_path=ROOT / "resources"))


@pytest.fixture(scope="session")
def live_server(live_app):
    """A real MTS server on a free local port, for the whole test session."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(live_app, port=port, log_level="warning"))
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


def choose(page, selector, value):
    """Change a select in #choices and wait until htmx has swapped and settled.

    htmx only activates the new block once it has settled (about 20 ms after the
    swap); a change before that goes unnoticed. A person is never that fast.
    """
    with page.expect_response("**/choices?*"):
        page.select_option(selector, value)
    page.wait_for_selector("#choices:not(.htmx-added):not(.htmx-settling)")


def no_sideways_scroll(page):
    return page.evaluate(
        "document.documentElement.scrollWidth <= document.documentElement.clientWidth"
    )


def transform_full_datacite(page):
    choose(page, "#source_schema", "datacite-4.7")
    choose(page, "#target_schema", "oai-dc")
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


@pytest.fixture
def no_dc_converters(live_app):
    """oai-dc without its converters: it can then only be used as XML."""
    catalog = live_app.state.service.catalog
    converters = catalog.converters
    catalog.converters = [c for c in converters if c.schema != "oai-dc"]
    yield
    catalog.converters = converters


def test_formats_follow_the_chosen_schemas(page, no_dc_converters):
    open_at(page, DESKTOP)
    inputs = page.locator("select[name=input_format] option:not([disabled])")
    choose(page, "#source_schema", "datacite-4.1")
    choose(page, "#target_schema", "datacite-4.1")
    expect(inputs).to_have_text(["JSON", "XML"])  # datacite-4.1 → datacite-4.1
    # With the keyboard, as a user would: End selects the last source, oai-dc.
    page.focus("#source_schema")
    with page.expect_response("**/choices?*"):
        page.keyboard.press("End")
    expect(inputs).to_have_text(["XML"])
    expect(page.locator("select[name=input_format] option[disabled]")).to_have_text(
        ["JSON (no converter)"]
    )
    # htmx keeps the focus on the changed select across the swap (it has an id).
    assert page.evaluate("document.activeElement.id") == "source_schema"


@pytest.fixture
def two_crosswalks(live_app):
    """A second datacite-4.7 → oai-dc crosswalk, as an instance owner could add."""
    service = live_app.state.service
    (first,) = service.catalog.crosswalks_between("datacite-4.7", "oai-dc")
    second = replace(
        first,
        id="datacite-4.7-to-dc-short",
        title="Short",
        description="Short one.",
        is_default=False,
    )
    service.catalog.crosswalks.append(second)
    # The service maps each operation to its engine at startup; do it for this one.
    service.operation_engines[second.id] = service.operation_engines[first.id]
    yield first, second
    service.catalog.crosswalks.remove(second)
    del service.operation_engines[second.id]


def test_a_second_crosswalk_gives_a_choice(page, two_crosswalks):
    first, second = two_crosswalks
    open_at(page, DESKTOP)
    expect(page.locator("#crosswalk_id")).to_have_count(0)
    choose(page, "#source_schema", "datacite-4.7")
    choose(page, "#target_schema", "oai-dc")
    # The choice appears, with the first crosswalk and its description.
    crosswalk = page.locator("#crosswalk_id")
    expect(crosswalk.locator("option")).to_have_text(
        [f"{first.title} {first.version}", f"{second.title} {second.version}"]
    )
    description = page.locator(".crosswalk-description")
    expect(description).to_have_text(first.description)
    # Choosing the second one changes the description and the crosswalk that runs.
    choose(page, "#crosswalk_id", second.id)
    expect(description).to_have_text("Short one.")
    page.set_input_files(
        "input[name=file]", ROOT / "examples/inputs/datacite-full-4.7.xml"
    )
    page.click("button[type=submit]")
    expect(page.locator(".field-summary")).to_be_visible()
    expect(page.locator("#result table").first).to_contain_text(second.id)


def test_report_details_link_opens_the_report(page):
    open_at(page, DESKTOP)
    transform_full_datacite(page)
    report = page.locator("details.report-details")
    expect(report).not_to_have_attribute("open", "")  # closed by default
    page.click(".field-summary-more a")
    # The browser opens the closed <details> around the link's target and scrolls to it.
    expect(report).to_have_attribute("open", "")
    heading = page.locator("#field-mappings")
    expect(heading).to_be_in_viewport()
    # Not hidden behind the sticky header (scroll-margin-top).
    header = page.locator("header").bounding_box()
    assert heading.bounding_box()["y"] >= header["y"] + header["height"]


def test_service_info_matrix_scrolls_inside_its_card_on_phones(page):
    open_at(page, PHONE)
    page.click("details.service-info summary")
    box = page.locator("details.service-info .table-scroll")
    expect(box.locator("table.matrix")).to_be_visible()
    # Wider than the phone, so it scrolls in its own box and the page doesn't.
    assert box.evaluate("e => e.scrollWidth > e.clientWidth")
    assert no_sideways_scroll(page)

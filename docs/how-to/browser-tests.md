# Test the web interface in a browser

`tests/test_browser.py` loads the web interface in a real browser (Chromium, through
[pytest-playwright](https://playwright.dev/python/docs/test-runners)) and checks what the HTML tests
can't see: the layout at phone, tablet and desktop width, the drop zone, and the form refreshing its
choices. The tests are optional and probably more than most changes need. For a small change, checking
the page in your browser's responsive mode is quicker.

## Install once

The tests need the `dev-ui` extra and a browser, which Playwright downloads to `~/.cache/ms-playwright`,
outside the project:

```bash
uv run --extra dev-ui playwright install --only-shell chromium
```

`--only-shell` downloads only Chromium's headless shell, which is all the normal test run needs. To
watch the tests or open a trace (below), install the full browser as well:

```bash
uv run --extra dev-ui playwright install chromium
```

On a fresh Ubuntu or WSL, Chromium may miss system libraries. Every test then fails with
`TargetClosedError: BrowserType.launch: Target page, context or browser has been closed`. Install them
with:

```bash
sudo apt install libnss3 libnspr4 libasound2t64
```

## Run the tests

```bash
uv run --extra dev --extra server --extra web --extra dev-ui pytest -v tests/test_browser.py
```

`-v` prints each test's name. Without the `dev-ui` extra, `pytest` skips `tests/test_browser.py` and runs
the other tests as usual.

To run some of the tests, give `-k` a part of their name. It must match: if pytest reports
`0 selected` or only `deselected`, check the spelling.

```bash
uv run --extra dev --extra server --extra web --extra dev-ui pytest -v tests/test_browser.py -k crosswalk
```

## Watch the tests in a window

`--headed` opens a visible browser window, and `--slowmo` waits between actions (in milliseconds), so
you can follow them:

```bash
uv run --extra dev --extra server --extra web --extra dev-ui pytest -v tests/test_browser.py \
  --headed --slowmo 500 -k second_crosswalk
```

On Windows with WSL 2 the window appears on the Windows desktop through WSLg. If nothing appears, check
that `echo $DISPLAY` prints `:0`.

Playwright doesn't move the real mouse pointer, so a select may seem to change by itself. To see exactly
what each step did, use a trace instead.

## Replay a test in the trace viewer

A trace records every step of a test. The trace viewer then shows, for each step, the exact call (for
example `select_option("#crosswalk_id", …)`), the page before and after, the element it acted on, where a
click landed, and the network requests and console messages.

Record a trace with `--tracing on`, then open it with `playwright show-trace`. For example, for the test
that checks the crosswalk choice:

```bash
uv run --extra dev --extra server --extra web --extra dev-ui pytest -v tests/test_browser.py \
  -k second_crosswalk --tracing on
uv run --extra dev-ui playwright show-trace \
  test-results/tests-test-browser-py-test-a-second-crosswalk-gives-a-choice-chromium/trace.zip
```

Each test gets its own folder in `test-results/` (ignored by git), named after the test. Every run
empties `test-results/` first, also when you select tests with `-k`, so a run that selects no test leaves
no trace to open.

To replay all browser tests, record them all and open the traces one by one. Close a viewer window to
open the next:

```bash
uv run --extra dev --extra server --extra web --extra dev-ui pytest tests/test_browser.py --tracing on
for trace in test-results/*/trace.zip; do
  uv run --extra dev-ui playwright show-trace "$trace"
done
```

`--tracing retain-on-failure` keeps traces only of failing tests, which is useful when you run all tests
and only want to look into a failure. `--screenshot only-on-failure` and `--video retain-on-failure` work
the same way.

## Step through a test

To pause before each step and continue by hand, run one test with Playwright's Inspector:

```bash
PWDEBUG=1 uv run --extra dev --extra server --extra web --extra dev-ui pytest tests/test_browser.py \
  -k second_crosswalk
```

## What the tests check

| Test | Checks |
|---|---|
| `test_no_sideways_scrolling` | No horizontal scrollbar at 360, 768 and 1440 px, before and after a transformation |
| `test_header_stays_in_view` | The header stays at the top after scrolling a long result on a phone |
| `test_footer_at_the_end_on_phones` | On a phone the footer appears at the end of the page |
| `test_footer_always_in_view_from_tablet_width` | From tablet width the footer is always in view |
| `test_chosen_file_name_is_shown` | The drop zone shows the name of the chosen file |
| `test_box_is_highlighted_while_a_file_is_dragged_over` | The drop zone is highlighted while a file is dragged over it |
| `test_totals_are_above_the_output` | The field totals appear above the output |
| `test_report_details_link_opens_the_report` | The "Report details" link next to the totals opens the closed report and scrolls to the field mappings, below the sticky header |
| `test_service_info_matrix_scrolls_inside_its_card_on_phones` | On a phone the Service info matrix scrolls sideways inside its card, while the page doesn't |
| `test_formats_follow_the_chosen_schemas` | The format lists refresh when the source schema changes, formats without a converter are greyed out, and the keyboard focus stays on the changed select |
| `test_a_second_crosswalk_gives_a_choice` | With two crosswalks for a schema pair, a Crosswalk choice appears, its description follows the choice, and the transformation uses the chosen crosswalk |

Dropping a real file from the desktop can't be automated, so check that by hand.

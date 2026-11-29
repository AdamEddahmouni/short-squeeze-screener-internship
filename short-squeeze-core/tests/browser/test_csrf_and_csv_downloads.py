"""Real-browser checks for CSRF enforcement, public-demo read-only mode, and CSV downloads.

The app is started on a live HTTP server in three configurations:

- ``FROZEN_DEMO`` with ``CSRF_PROTECTION=1`` for the explicit CSRF and CSV flow;
- ``CLOUD_PROVIDER_MODE`` with no CSRF override, proving enforcement is the
  default in cloud mode;
- ``FROZEN_DEMO`` with the public-demo profile, proving the UI hides mutation
  controls and the server rejects writes.

The guided demo's eight fictional rows make the exports deterministic. The CSV
case applies ``min_price=5`` and a descending percent-change sort in the browser,
then asserts the exact filtered rows and order in both downloaded CSVs.

Install the optional browser dependency and Chromium first:

    python -m pip install -e ".[test,browser]"
    python -m playwright install --with-deps chromium
    make test-browser
"""

from __future__ import annotations

import csv
import io
import threading
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlparse

import pytest

pytest.importorskip(
    "playwright.sync_api", reason='install the browser extra: pip install -e ".[test,browser]"'
)

from playwright.sync_api import BrowserContext, Page, sync_playwright

from apps.research_screener import session_state
from apps.research_screener.deployment import DeploymentMode
from apps.research_screener.guided_demo import build_guided_demo_session
from apps.research_screener.server import ScreenerHandler, build_server, find_free_port

#: The guided demo has eight rows (DEMO1…DEMO8). A minimum price of 5 drops
#: DEMO4 (3.10) and DEMO8 (4.45); a descending percent-change sort then orders
#: the remaining six. Both exports must reproduce exactly these rows and order.
FILTER_MIN_PRICE = "5"
EXPECTED_FILTERED_ROWS = (
    ("DEMO5", "9.6", "29.1503"),
    ("DEMO1", "7.4", "21.3951"),
    ("DEMO2", "11.2", "18.4834"),
    ("DEMO3", "5.85", "13.6275"),
    ("DEMO7", "6.25", "8.7656"),
    ("DEMO6", "14.8", "1.4623"),
)
EXPECTED_FILTERED_SYMBOLS = ",".join(row[0] for row in EXPECTED_FILTERED_ROWS)
REFRESH_PATHS = frozenset({"/api/discovery/refresh", "/api/live/refresh"})


@contextmanager
def _running_guided_server(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    port: int,
    mode: DeploymentMode,
    public_demo: bool = False,
    csrf: str | None = "1",
):
    if csrf is None:
        monkeypatch.delenv("CSRF_PROTECTION", raising=False)
    else:
        monkeypatch.setenv("CSRF_PROTECTION", csrf)
    monkeypatch.setenv("GUIDED_DEMO", "1")
    monkeypatch.delenv("SQUEEZE_PUBLIC_DEMO", raising=False)
    if public_demo:
        # The handler's rate map is process-wide; earlier tests must not consume
        # this public demo's stricter request budget.
        with ScreenerHandler._rate_lock:
            ScreenerHandler._rate_map.clear()

    session_state.reset_session(build_guided_demo_session())
    server = build_server(
        find_free_port(port),
        export_dir=tmp_path,
        deployment_mode=mode,
        public_demo=public_demo,
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, bound_port = server.server_address[0], server.server_address[1]
    try:
        yield f"http://{host}:{bound_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        session_state.reset_session()


@pytest.fixture
def guided_csrf_server(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    with _running_guided_server(
        tmp_path,
        monkeypatch,
        port=8970,
        mode=DeploymentMode.FROZEN_DEMO,
        csrf="1",
    ) as base:
        yield base


@pytest.fixture
def cloud_default_csrf_server(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    with _running_guided_server(
        tmp_path,
        monkeypatch,
        port=8980,
        mode=DeploymentMode.CLOUD_PROVIDER_MODE,
        csrf=None,
    ) as base:
        yield base


@pytest.fixture
def public_demo_server(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    with _running_guided_server(
        tmp_path,
        monkeypatch,
        port=8990,
        mode=DeploymentMode.FROZEN_DEMO,
        public_demo=True,
        csrf=None,
    ) as base:
        yield base


@contextmanager
def _browser_page():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, args=["--no-sandbox"])
        try:
            context = browser.new_context(accept_downloads=True)
            page = context.new_page()
            page.set_default_timeout(15000)
            yield context, page
        finally:
            browser.close()


def _csrf_payload(page: Page) -> dict[str, object]:
    return page.evaluate(
        """async () => {
            const response = await fetch('/api/csrf-token');
            return {status: response.status, body: await response.json()};
        }"""
    )


def _assert_http_only_csrf_cookie(context: BrowserContext) -> None:
    csrf_cookie = next(
        (cookie for cookie in context.cookies() if cookie["name"] == "squeeze_csrf"),
        None,
    )
    assert csrf_cookie is not None
    assert csrf_cookie["httpOnly"] is True


def _download_csv(page: Page, tmp_path: Path) -> tuple[Path, str]:
    with page.expect_download(timeout=15000) as download_info:
        page.click("#btn-export-csv")
    download = download_info.value
    path = tmp_path / download.suggested_filename
    download.save_as(str(path))
    return path, download.suggested_filename


def _parse_csv(text: str) -> tuple[dict[str, str], str, list[str]]:
    lines = text.splitlines()
    metadata: dict[str, str] = {}
    index = 0
    while index < len(lines) and lines[index].startswith("# "):
        key, _, value = lines[index][2:].partition("=")
        metadata[key] = value
        index += 1

    assert index < len(lines), "CSV is missing its header row"
    header = lines[index]
    rows = [line for line in lines[index + 1 :] if line]
    assert metadata.get("rows") == str(len(rows)), "CSV metadata row count is wrong"
    return metadata, header, rows


def _records(header: str, rows: list[str]) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO("\n".join([header, *rows]))))


def _is_screener_response(response) -> bool:
    return (
        response.request.method == "GET"
        and urlparse(response.url).path == "/api/screener"
    )


def _wait_for_refresh_posts(page: Page) -> set[str]:
    """Click Refresh and wait for both of its POST responses, not a fixed sleep."""
    seen: set[str] = set()

    def both_refresh_posts(response) -> bool:
        request = response.request
        path = urlparse(request.url).path
        if request.method != "POST" or path not in REFRESH_PATHS:
            return False
        seen.add(path)
        return seen == REFRESH_PATHS

    with page.expect_response(both_refresh_posts, timeout=15000) as last_response:
        page.click("#btn-refresh-now")
    assert last_response.value.status == 200
    return seen


def test_csrf_token_flow_and_both_csv_downloads(
    guided_csrf_server: str, tmp_path: Path
) -> None:
    base = guided_csrf_server
    posts: list[dict[str, object]] = []
    responses: list[dict[str, object]] = []
    page_errors: list[str] = []

    def on_request(request) -> None:
        if request.method == "POST" and "/api/" in request.url:
            token = request.headers.get("x-csrf-token", "")
            posts.append(
                {
                    "path": urlparse(request.url).path,
                    "has_token": bool(token),
                    "token_length": len(token),
                }
            )

    def on_response(response) -> None:
        request = response.request
        if request.method == "POST" and "/api/" in request.url:
            responses.append(
                {
                    "path": urlparse(request.url).path,
                    "status": response.status,
                    "has_token": bool(request.headers.get("x-csrf-token")),
                }
            )

    with _browser_page() as (context, page):
        page.on("request", on_request)
        page.on("response", on_response)
        page.on("pageerror", lambda error: page_errors.append(str(error)))

        page.goto(base + "/", wait_until="domcontentloaded")
        # Wait for the guided demo's populated current screen (eight rows), not
        # just the frozen placeholder, so the refresh wait below cannot match the
        # page load's own POSTs.
        page.wait_for_function(
            """() => document.querySelectorAll('#scanner-body tr[data-symbol]').length === 8
            && document.querySelector('#btn-mode-live').getAttribute('aria-pressed') === 'true'"""
        )

        token = _csrf_payload(page)
        assert token["status"] == 200
        assert token["body"]["csrf_protection"] is True
        _assert_http_only_csrf_cookie(context)

        # A raw mutation without the header must be rejected even with the
        # HttpOnly cookie already present.
        unauthenticated_status = page.evaluate(
            """async () => {
                const response = await fetch('/api/live/refresh', {method: 'POST'});
                return response.status;
            }"""
        )
        assert unauthenticated_status == 403

        refresh_posts = _wait_for_refresh_posts(page)
        assert refresh_posts == set(REFRESH_PATHS)

        authenticated_posts = [post for post in posts if post["has_token"]]
        assert authenticated_posts, "the browser never attached the CSRF header"
        assert all(post["token_length"] == 64 for post in authenticated_posts)
        assert any(post["path"] == "/api/discovery/refresh" for post in authenticated_posts)
        assert any(post["path"] == "/api/live/refresh" for post in authenticated_posts)

        authenticated_responses = [
            response for response in responses if response["has_token"]
        ]
        assert authenticated_responses
        assert all(response["status"] == 200 for response in authenticated_responses)
        assert any(
            response["status"] == 403 and not response["has_token"]
            for response in responses
        )

        # Export what the user selected: filter to price >= 5, then sort by
        # percent change descending. The displayed rows and the CSV must agree.
        page.click("#more-filters summary")
        page.fill("#filter-min-price", FILTER_MIN_PRICE)
        page.press("#filter-min-price", "Tab")
        page.click('#scanner-head th[data-key="percentage_change"]')
        assert (
            page.get_attribute(
                '#scanner-head th[data-key="percentage_change"]', "aria-sort"
            )
            == "descending"
        )
        page.wait_for_function(
            "expected => Array.from(document.querySelectorAll("
            "'#scanner-body tr[data-symbol]'))"
            ".map(row => row.dataset.symbol).join(',') === expected",
            arg=EXPECTED_FILTERED_SYMBOLS,
        )

        scanner_path, scanner_name = _download_csv(page, tmp_path)
        scanner_text = scanner_path.read_text(encoding="utf-8")
        scanner_meta, scanner_header, scanner_rows = _parse_csv(scanner_text)
        assert scanner_name.endswith(".csv")
        assert scanner_path.stat().st_size > 0
        assert scanner_meta["mode"] == "CURRENT"
        # The scanner names filters from their DOM ids (``filter-min-price``),
        # while the advanced page uses API parameter names (``min_price``).
        assert scanner_meta["filters"] == f"min-price={FILTER_MIN_PRICE}"
        assert scanner_meta["sort"] == "percentage_change desc"
        assert len(scanner_header.split(",")) == 12
        assert scanner_header.startswith("symbol,price,change_pct,")
        scanner_records = _records(scanner_header, scanner_rows)
        assert [
            (row["symbol"], row["price"], row["change_pct"]) for row in scanner_records
        ] == list(EXPECTED_FILTERED_ROWS)

        page.goto(base + "/advanced", wait_until="domcontentloaded")
        page.wait_for_function(
            "() => document.querySelector('#row-count').textContent.trim() === '8 symbols'"
        )
        page.click("#btn-more-filters")
        with page.expect_response(_is_screener_response, timeout=15000) as sort_response:
            page.select_option("#sort-key", "percentage_change")
        assert sort_response.value.status == 200
        with page.expect_response(_is_screener_response, timeout=15000) as desc_response:
            page.check("#sort-desc")
        assert desc_response.value.status == 200
        with page.expect_response(_is_screener_response, timeout=15000) as filter_response:
            page.fill("#filter-min-price", FILTER_MIN_PRICE)
            page.press("#filter-min-price", "Tab")
        assert filter_response.value.status == 200
        page.wait_for_function(
            "() => document.querySelector('#row-count').textContent.trim() === '6 symbols'"
        )

        advanced_path, advanced_name = _download_csv(page, tmp_path)
        advanced_text = advanced_path.read_text(encoding="utf-8")
        advanced_meta, advanced_header, advanced_rows = _parse_csv(advanced_text)
        assert advanced_name.endswith(".csv")
        assert advanced_path.stat().st_size > 0
        assert advanced_meta["mode"] == "CURRENT"
        assert advanced_meta["filters"] == f"min_price={FILTER_MIN_PRICE}"
        assert advanced_meta["sort"] == "percentage_change desc"
        assert len(advanced_header.split(",")) > 40
        assert advanced_header.startswith("symbol,data_mode,mode_label,")
        advanced_records = _records(advanced_header, advanced_rows)
        assert [
            (row["symbol"], row["last"], row["percentage_change"])
            for row in advanced_records
        ] == list(EXPECTED_FILTERED_ROWS)

        assert page_errors == []


def test_cloud_mode_enforces_csrf_by_default(cloud_default_csrf_server: str) -> None:
    base = cloud_default_csrf_server
    posts: list[dict[str, object]] = []
    responses: list[dict[str, object]] = []
    page_errors: list[str] = []

    def on_request(request) -> None:
        if request.method == "POST" and "/api/" in request.url:
            token = request.headers.get("x-csrf-token", "")
            posts.append({"path": urlparse(request.url).path, "has_token": bool(token)})

    def on_response(response) -> None:
        request = response.request
        if request.method == "POST" and "/api/" in request.url:
            responses.append(
                {
                    "path": urlparse(request.url).path,
                    "status": response.status,
                    "has_token": bool(request.headers.get("x-csrf-token")),
                }
            )

    with _browser_page() as (context, page):
        page.on("request", on_request)
        page.on("response", on_response)
        page.on("pageerror", lambda error: page_errors.append(str(error)))

        page.goto(base + "/", wait_until="domcontentloaded")
        page.wait_for_function(
            "document.querySelectorAll('#scanner-body tr').length > 0"
        )

        # The fixture deletes CSRF_PROTECTION. This value comes only from the
        # CLOUD_PROVIDER_MODE default.
        token = _csrf_payload(page)
        assert token["status"] == 200
        assert token["body"]["csrf_protection"] is True
        _assert_http_only_csrf_cookie(context)

        unauthenticated = page.evaluate(
            """async () => {
                const response = await fetch('/api/live/refresh', {method: 'POST'});
                return {status: response.status, body: await response.json()};
            }"""
        )
        assert unauthenticated["status"] == 403
        assert "csrf" in unauthenticated["body"]["error"].lower()

        authenticated_status = page.evaluate(
            """async (token) => {
                const response = await fetch('/api/live/refresh', {
                    method: 'POST',
                    headers: {'X-CSRF-Token': token},
                });
                return response.status;
            }""",
            token["body"]["csrf_token"],
        )
        assert authenticated_status == 200

        authenticated_posts = [post for post in posts if post["has_token"]]
        assert authenticated_posts
        assert authenticated_posts[0]["path"] in (
            "/api/discovery/refresh",
            "/api/live/refresh",
        )
        authenticated_responses = [
            response for response in responses if response["has_token"]
        ]
        assert authenticated_responses
        assert all(response["status"] == 200 for response in authenticated_responses)
        assert any(
            response["status"] == 403 and not response["has_token"]
            for response in responses
        )
        assert page_errors == []


def test_public_demo_hides_mutation_controls_and_rejects_writes(
    public_demo_server: str,
) -> None:
    base = public_demo_server
    posts: list[dict[str, object]] = []
    page_errors: list[str] = []

    def on_request(request) -> None:
        if request.method == "POST" and "/api/" in request.url:
            posts.append({"path": urlparse(request.url).path})

    with _browser_page() as (_context, page):
        page.on("request", on_request)
        page.on("pageerror", lambda error: page_errors.append(str(error)))

        page.goto(base + "/", wait_until="domcontentloaded")
        page.wait_for_function(
            """document.body.classList.contains('public-demo')
            && document.querySelectorAll('#scanner-body tr').length > 0"""
        )

        meta = page.evaluate(
            """async () => {
                const response = await fetch('/api/meta');
                return {status: response.status, body: await response.json()};
            }"""
        )
        assert meta["status"] == 200
        assert meta["body"]["public_demo"] is True
        assert meta["body"]["read_only"] is True

        controls = page.eval_on_selector_all(
            "[data-mutation-control]",
            """nodes => nodes.map(node => ({
                id: node.id,
                hidden: node.hidden,
                display: getComputedStyle(node).display,
                ariaHidden: node.getAttribute('aria-hidden'),
                disabled: 'disabled' in node ? node.disabled : null,
            }))""",
        )
        assert controls
        assert all(control["hidden"] for control in controls)
        assert all(control["display"] == "none" for control in controls)
        assert all(control["ariaHidden"] == "true" for control in controls)
        assert any(control["disabled"] is True for control in controls)
        assert all(
            control["disabled"] is True
            for control in controls
            if control["disabled"] is not None
        )
        assert page.is_visible("#btn-export-csv")

        # A public-demo page must not attempt mutations while loading.
        assert posts == []

        write = page.evaluate(
            """async () => {
                const response = await fetch('/api/live/refresh', {method: 'POST'});
                return {status: response.status, body: await response.json()};
            }"""
        )
        assert write["status"] == 403
        assert "read-only" in write["body"]["error"].lower()
        assert page_errors == []

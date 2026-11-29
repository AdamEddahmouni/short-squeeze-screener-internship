"""Real-browser checks for CSRF enforcement and CSV downloads.

The app is started on a live HTTP server with CSRF forced on. Chromium must:
- obtain the CSRF token/cookie and attach the header to mutating requests;
- receive 403 for a raw mutation without the header;
- download both the scanner and advanced CSV views with metadata and rows.

Install the optional browser dependency and Chromium first:

    python -m pip install -e ".[test,browser]"
    python -m playwright install chromium
    make test-browser
"""

from __future__ import annotations

import threading
from pathlib import Path
from urllib.parse import urlparse

import pytest

pytest.importorskip(
    "playwright.sync_api", reason='install the browser extra: pip install -e ".[test,browser]"'
)

from playwright.sync_api import Page, sync_playwright

from apps.research_screener import session_state
from apps.research_screener.deployment import DeploymentMode
from apps.research_screener.guided_demo import build_guided_demo_session
from apps.research_screener.server import build_server, find_free_port


@pytest.fixture
def guided_csrf_server(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("CSRF_PROTECTION", "1")
    monkeypatch.setenv("GUIDED_DEMO", "1")
    monkeypatch.delenv("SQUEEZE_PUBLIC_DEMO", raising=False)
    session_state.reset_session(build_guided_demo_session())
    server = build_server(
        find_free_port(8970),
        export_dir=tmp_path,
        deployment_mode=DeploymentMode.FROZEN_DEMO,
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[0], server.server_address[1]
    try:
        yield f"http://{host}:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        session_state.reset_session()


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

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True, args=["--no-sandbox"]
        )
        context = browser.new_context(accept_downloads=True)
        page = context.new_page()
        page.set_default_timeout(15000)
        page.on("request", on_request)
        page.on("response", on_response)
        page.on("pageerror", lambda error: page_errors.append(str(error)))

        page.goto(base + "/", wait_until="domcontentloaded")
        page.wait_for_function(
            "document.querySelectorAll('#scanner-body tr').length > 0"
        )

        token = page.evaluate(
            """async () => {
                const response = await fetch('/api/csrf-token');
                return {status: response.status, body: await response.json()};
            }"""
        )
        assert token["status"] == 200
        assert token["body"]["csrf_protection"] is True
        cookies = context.cookies()
        csrf_cookie = next(
            (cookie for cookie in cookies if cookie["name"] == "squeeze_csrf"), None
        )
        assert csrf_cookie is not None
        assert csrf_cookie["httpOnly"] is True

        # A raw mutation without the header must be rejected even with the
        # HttpOnly cookie already present.
        unauthenticated_status = page.evaluate(
            """async () => {
                const response = await fetch('/api/live/refresh', {method: 'POST'});
                return response.status;
            }"""
        )
        assert unauthenticated_status == 403

        page.click("#btn-refresh-now")
        page.wait_for_timeout(1200)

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

        scanner_path, scanner_name = _download_csv(page, tmp_path)
        scanner_text = scanner_path.read_text(encoding="utf-8")
        scanner_meta, scanner_header, scanner_rows = _parse_csv(scanner_text)
        assert scanner_name.endswith(".csv")
        assert scanner_path.stat().st_size > 0
        assert scanner_meta["mode"] == "CURRENT"
        assert scanner_meta["filters"] == "none"
        assert len(scanner_header.split(",")) == 12
        assert scanner_header.startswith("symbol,price,change_pct,")
        assert scanner_rows

        page.goto(base + "/advanced", wait_until="domcontentloaded")
        page.wait_for_function(
            "document.querySelectorAll('#screener-body tr').length > 0"
        )
        advanced_path, advanced_name = _download_csv(page, tmp_path)
        advanced_text = advanced_path.read_text(encoding="utf-8")
        advanced_meta, advanced_header, advanced_rows = _parse_csv(advanced_text)
        assert advanced_name.endswith(".csv")
        assert advanced_path.stat().st_size > 0
        assert advanced_meta["mode"] == "CURRENT"
        assert advanced_meta["filters"] == "none"
        assert len(advanced_header.split(",")) > 40
        assert advanced_header.startswith("symbol,data_mode,mode_label,")
        assert advanced_rows

        assert page_errors == []
        browser.close()

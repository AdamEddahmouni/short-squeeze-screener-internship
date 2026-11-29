"""Read-only public demo profile.

The profile is intentionally fail-closed: it cannot run in a provider-capable
mode, it rejects every mutation and sensitive read, and it still serves the
frozen/guided research surface with a restrictive CSP.
"""

from __future__ import annotations

import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from apps.research_screener.deployment import DeploymentMode
from apps.research_screener.server import ScreenerHandler, build_server, find_free_port


@pytest.fixture
def public_demo_server(tmp_path):
    # The handler's rate map is process-wide; earlier tests must not consume
    # this public demo's stricter request budget.
    with ScreenerHandler._rate_lock:
        ScreenerHandler._rate_map.clear()
    server = build_server(
        find_free_port(9160),
        export_dir=tmp_path,
        deployment_mode=DeploymentMode.FROZEN_DEMO,
        public_demo=True,
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        yield base
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_public_demo_requires_frozen_mode():
    with pytest.raises(ValueError, match="FROZEN_DEMO"):
        build_server(
            0,
            deployment_mode=DeploymentMode.CLOUD_PROVIDER_MODE,
            public_demo=True,
        )


def test_public_demo_environment_also_requires_frozen_mode(monkeypatch):
    monkeypatch.setenv("SQUEEZE_PUBLIC_DEMO", "1")
    with pytest.raises(ValueError, match="FROZEN_DEMO"):
        build_server(0, deployment_mode=DeploymentMode.LOCAL_FULL)


def test_public_demo_meta_and_security_headers(public_demo_server):
    with urlopen(public_demo_server + "/api/meta", timeout=15) as response:
        headers = response.headers
        payload = json.loads(response.read())

    assert payload["public_demo"] is True
    assert payload["read_only"] is True
    assert payload["predictive_validation"] == "NOT_COMPLETED"

    csp = headers.get("Content-Security-Policy", "")
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "style-src 'self' 'unsafe-inline'" in csp
    assert "img-src 'self' data:" in csp
    assert "frame-ancestors 'none'" in csp
    assert headers.get("Referrer-Policy") == "no-referrer"
    assert "camera=()" in headers.get("Permissions-Policy", "")
    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-Frame-Options") == "DENY"


def test_public_demo_rejects_mutations(public_demo_server):
    request = Request(
        public_demo_server + "/api/live/clear",
        method="POST",
        data=b"{}",
        headers={"Content-Type": "application/json"},
    )
    with pytest.raises(HTTPError) as exc:
        urlopen(request, timeout=15)

    assert exc.value.code == 403
    body = json.loads(exc.value.read())
    assert "read-only" in body["error"].lower()


def test_public_demo_blocks_sensitive_reads(public_demo_server):
    for path in (
        "/api/export?mode=FROZEN_RESEARCH",
        "/api/logs/status",
        "/api/collectors/status",
        "/api/phase-3d/registry",
    ):
        with pytest.raises(HTTPError) as exc:
            urlopen(public_demo_server + path, timeout=15)
        assert exc.value.code == 403, path


def test_public_demo_still_serves_frozen_research(public_demo_server):
    with urlopen(
        public_demo_server + "/api/screener?mode=FROZEN_RESEARCH", timeout=15
    ) as response:
        payload = json.loads(response.read())

    assert response.status == 200
    assert payload["row_count"] == 13


def test_public_demo_can_bind_all_interfaces():
    server = build_server(
        0,
        host="0.0.0.0",
        deployment_mode=DeploymentMode.FROZEN_DEMO,
        public_demo=True,
    )
    try:
        assert server.public_demo is True
    finally:
        server.server_close()

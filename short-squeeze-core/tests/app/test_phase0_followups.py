"""Phase 0 follow-up contracts: deploy truth, acceptance smoke, and URL honesty."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT.parent
DEPLOY_WORKFLOW = REPO / ".github" / "workflows" / "deploy-railway.yml"


def test_deploy_workflow_uses_a_configured_url_and_runs_acceptance():
    text = DEPLOY_WORKFLOW.read_text(encoding="utf-8")

    assert "vars.DEPLOY_URL" in text
    assert "tools/integration_acceptance.py" in text
    assert "short-squeeze-screener-production.up.railway.app" not in text
    assert "reconcile-statuses" not in text

    # Success statuses must follow, not precede, the health/acceptance checks.
    assert text.index("Integration acceptance") < text.index("Commit statuses updated")


def test_readmes_do_not_advertise_an_unverified_hosted_demo():
    root_readme = (REPO / "README.md").read_text(encoding="utf-8")
    core_readme = (ROOT / "README.md").read_text(encoding="utf-8")

    assert "No hosted demo is advertised" in root_readme
    assert "No hosted demo is advertised" in core_readme
    assert "railway.app/button.svg" not in core_readme


def test_browser_fetch_attaches_csrf_tokens_for_mutations():
    shared = (ROOT / "apps" / "research_screener" / "static" / "shared.js").read_text(
        encoding="utf-8"
    )

    assert "ensureCsrfToken" in shared
    assert 'headers.set("X-CSRF-Token", token)' in shared


def test_csv_download_keeps_the_object_url_alive():
    shared = (ROOT / "apps" / "research_screener" / "static" / "shared.js").read_text(
        encoding="utf-8"
    )

    assert "document.body.appendChild(anchor)" in shared
    assert "setTimeout(() => URL.revokeObjectURL(url), 1000)" in shared

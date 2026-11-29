from __future__ import annotations

import json

import pytest

from apps.research_screener import snapshot
from apps.research_screener.frozen_demo import load_frozen_demo
from apps.research_screener.guided_demo import (
    GUIDED_DEMO_NOTICE,
    PROFILES,
    build_guided_demo_session,
    demo_notice_for,
    guided_demo_enabled,
)
from apps.research_screener.session_state import reset_session


@pytest.fixture()
def guided_session():
    session = build_guided_demo_session()
    reset_session(session)
    try:
        yield session
    finally:
        reset_session(None)


def test_guided_session_populates_every_professional_classification(guided_session) -> None:
    rows = guided_session.rows()
    assert len(rows) == len(PROFILES) == 8
    assert {row["symbol"] for row in rows} == {profile.symbol for profile in PROFILES}

    classifications = {row["adam_classification"] for row in rows}
    assert {"PRIME", "SUBPRIME", "WATCH", "NOT_QUALIFIED", "UNEVALUABLE"} <= classifications

    for row in rows:
        counts = row["phase3a"]["counts"]
        assert sum(counts.values()) == 25
        assert row["research_detection"]["status"] == "DETECTED"
        assert row["fields"]["last"]["status"] == "KNOWN"
        assert row["fields"]["percentage_change"]["status"] == "KNOWN"

    evaluable = [row for row in rows if row["adam_classification"] != "UNEVALUABLE"]
    assert len(evaluable) >= 6
    for row in evaluable:
        assert row["pressure"] is not None
        assert row["ignition"] is not None


def test_guided_session_is_deterministic_in_shape(guided_session) -> None:
    first = [(row["symbol"], row["adam_classification"]) for row in guided_session.rows()]
    second_session = build_guided_demo_session()
    second = [(row["symbol"], row["adam_classification"]) for row in second_session.rows()]
    assert first == second


def test_guided_notice_reaches_current_snapshot_and_health(guided_session) -> None:
    payload = snapshot.current_snapshot()
    assert payload["guided_demo"] is True
    assert payload["demo_notice"] == GUIDED_DEMO_NOTICE
    assert GUIDED_DEMO_NOTICE in payload["header"]["banners"]
    assert "GUIDED SYNTHETIC DEMO" in payload["header"]["mode_label"]
    assert payload["row_count"] == 8

    health = snapshot.health()
    assert health["guided_demo"] is True
    assert health["current_mode_available"] is True
    assert health["market_data_mode"] == "SYNTHETIC"
    names = {entry["name"] for entry in health["providers"]}
    assert "Guided demo market data" in names
    assert "Frozen Research Artifacts" in names
    assert all(entry["state"] == "AVAILABLE" for entry in health["providers"])


def test_frozen_research_cases_never_contain_synthetic_rows(guided_session) -> None:
    frozen = load_frozen_demo()
    assert frozen["mode"] == "FROZEN_DEMO"
    assert len(frozen["rows"]) == 13
    encoded = json.dumps(frozen).lower()
    assert "demo1" not in encoded
    assert "guided" not in encoded
    assert frozen["totals"] == {"PASS": 97, "FAIL": 20, "UNKNOWN": 208}


def test_demo_notice_helpers(guided_session) -> None:
    assert demo_notice_for(guided_session) == GUIDED_DEMO_NOTICE
    assert demo_notice_for(object()) is None
    assert guided_demo_enabled() is False

    import os

    os.environ["GUIDED_DEMO"] = "1"
    try:
        assert guided_demo_enabled() is True
    finally:
        os.environ.pop("GUIDED_DEMO", None)

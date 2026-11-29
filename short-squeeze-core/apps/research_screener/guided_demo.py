"""Guided synthetic demo for the read-only research screener.

The sanitized frozen research fixture is deliberately complete but *fieldless*:
thirteen historical cases, twenty-five rules each, and no market observations. That
is the right artifact for an evidence audit, and the wrong first impression for a
visitor who wants to see the current-screen workflow.

This module supplies a deterministic, entirely offline provider bundle so the
current screen, methodology comparison, evidence drawer and research summary can be
shown with populated rows. Every symbol is fictional (``DEMO1`` ... ``DEMO8``), every
headline is invented, and every payload carries :data:`GUIDED_DEMO_NOTICE`. Nothing
here touches a network socket, an account, an order surface, or the frozen research
dataset.

The providers implement the same read-only surface as the live adapters, so the
real session, evaluation, evidence and presentation code paths all run unchanged.
This is a *presentation fixture*, never validation evidence: the API reports
``predictive_validation: NOT_COMPLETED`` and the UI banner says so on every screen.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from . import discovery as discovery_module
from .finviz_live import FinvizRow
from .ibkr_session import QuoteTicks, ScannerRow
from .live_providers import ProviderBundle
from .provider_session import (
    CallStatus,
    CurrentBar,
    ProviderCallState,
    SymbolCollection,
)

GUIDED_DEMO_ENV = "GUIDED_DEMO"
GUIDED_DEMO_NOTICE = (
    "GUIDED SYNTHETIC DEMO — FICTIONAL SECURITIES, INVENTED HEADLINES, "
    "SYNTHETIC PRICES. NOT MARKET DATA. NOT PREDICTIVE VALIDATION."
)
GUIDED_DEMO_SOURCE = "GUIDED_DEMO"

STATUS_NAMES = (
    "connection", "scanner", "quote", "historical", "borrow", "news",
    "short_interest", "float", "sec", "halts", "pacing",
)


def _now() -> datetime:
    return datetime.now(tz=UTC)


def _iso(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def guided_demo_enabled() -> bool:
    """Whether this process was started as the guided synthetic demo."""
    return os.environ.get(GUIDED_DEMO_ENV, "").strip().lower() in {"1", "true", "yes"}


@dataclass(frozen=True, slots=True)
class DemoProfile:
    """One fictional company and the observations that produce its classification."""

    symbol: str
    company: str
    sector: str
    industry: str
    price: float
    change_pct: float
    rel_volume: float | None
    avg_volume: int
    float_shares: float | None
    short_float_pct: float | None
    short_ratio: float | None
    borrow_fee: float
    shortable_shares: float | None
    shortable_indicator: float
    headlines: tuple[tuple[float, str], ...] = ()
    sec_hours_ago: float | None = None
    sentiment: str = "NEUTRAL"
    earnings_date: str | None = None

    @property
    def market_cap(self) -> float:
        return self.price * float(self.float_shares or 0) * 1.4


PROFILES: tuple[DemoProfile, ...] = (
    # Prime: thin float, hard-to-borrow, heavy short interest, fresh catalyst.
    DemoProfile(
        symbol="DEMO1",
        company="Demo One Dynamics Inc.",
        sector="Industrials",
        industry="Specialty Machinery",
        price=7.40,
        change_pct=22.0,
        rel_volume=8.5,
        avg_volume=1_400_000,
        float_shares=9_000_000,
        short_float_pct=30.0,
        short_ratio=7.2,
        borrow_fee=68.0,
        shortable_shares=360_000,
        shortable_indicator=3.0,
        headlines=(
            (2.5, "Demo One Dynamics announces multi-year supply agreement"),
            (6.0, "Demo One Dynamics schedules accelerated production update"),
        ),
        sec_hours_ago=5.0,
        sentiment="POSITIVE",
        earnings_date="Dec 04 AMC",
    ),
    # Subprime: pressure clears, ignition is present but short of prime.
    DemoProfile(
        symbol="DEMO2",
        company="Demo Two Materials Corp.",
        sector="Basic Materials",
        industry="Specialty Chemicals",
        price=11.20,
        change_pct=19.0,
        rel_volume=5.5,
        avg_volume=900_000,
        float_shares=10_000_000,
        short_float_pct=26.0,
        short_ratio=6.0,
        borrow_fee=41.0,
        shortable_shares=400_000,
        shortable_indicator=2.0,
        headlines=(
            (30.0, "Demo Two Materials raises fourth-quarter volume outlook"),
        ),
        sentiment="POSITIVE",
        earnings_date="Dec 11 BMO",
    ),
    # Watch: balanced but below the subprime floor.
    DemoProfile(
        symbol="DEMO3",
        company="Demo Three Systems Ltd.",
        sector="Technology",
        industry="Application Software",
        price=5.85,
        change_pct=14.0,
        rel_volume=4.5,
        avg_volume=1_100_000,
        float_shares=18_000_000,
        short_float_pct=20.0,
        short_ratio=4.0,
        borrow_fee=18.0,
        shortable_shares=540_000,
        shortable_indicator=2.0,
        headlines=(
            (20.0, "Demo Three Systems wins regional distribution contract"),
        ),
        sentiment="NEUTRAL",
        earnings_date="Dec 18 AMC",
    ),
    # Watch: extreme pressure, no ignition. Shows the two dimensions disagreeing.
    DemoProfile(
        symbol="DEMO4",
        company="Demo Four Holdings Inc.",
        sector="Consumer Cyclical",
        industry="Apparel Retailing",
        price=3.10,
        change_pct=0.5,
        rel_volume=0.8,
        avg_volume=700_000,
        float_shares=8_000_000,
        short_float_pct=32.0,
        short_ratio=8.0,
        borrow_fee=92.0,
        shortable_shares=40_000,
        shortable_indicator=3.0,
        headlines=(),
        sec_hours_ago=None,
        sentiment="NEGATIVE",
        earnings_date="Dec 20 BMO",
    ),
    # Watch: ignition only. A low-float momentum name with mild short interest.
    DemoProfile(
        symbol="DEMO5",
        company="Demo Five Robotics Inc.",
        sector="Technology",
        industry="Scientific Instruments",
        price=9.60,
        change_pct=30.0,
        rel_volume=9.0,
        avg_volume=300_000,
        float_shares=4_000_000,
        short_float_pct=8.0,
        short_ratio=1.5,
        borrow_fee=6.0,
        shortable_shares=360_000,
        shortable_indicator=2.0,
        headlines=(
            (10.0, "Demo Five Robotics unveils next-generation actuator line"),
            (22.0, "Demo Five Robotics names new operating chief"),
        ),
        sentiment="POSITIVE",
        earnings_date="Dec 09 AMC",
    ),
    # Not qualified: complete evidence, no squeeze and no ignition.
    DemoProfile(
        symbol="DEMO6",
        company="Demo Six Utilities Corp.",
        sector="Utilities",
        industry="Regulated Electric",
        price=14.80,
        change_pct=1.5,
        rel_volume=1.0,
        avg_volume=2_200_000,
        float_shares=45_000_000,
        short_float_pct=5.0,
        short_ratio=1.1,
        borrow_fee=3.0,
        shortable_shares=None,
        shortable_indicator=1.0,
        headlines=(),
        sec_hours_ago=None,
        sentiment="NEUTRAL",
        earnings_date="Dec 15 BMO",
    ),
    # Unevaluable: the short-interest leg is missing. It is *not* zero.
    DemoProfile(
        symbol="DEMO7",
        company="Demo Seven Networks Inc.",
        sector="Communication Services",
        industry="Telecom Services",
        price=6.25,
        change_pct=9.0,
        rel_volume=3.0,
        avg_volume=800_000,
        float_shares=14_000_000,
        short_float_pct=None,
        short_ratio=None,
        borrow_fee=12.0,
        shortable_shares=700_000,
        shortable_indicator=2.0,
        headlines=(
            (8.0, "Demo Seven Networks expands wholesale capacity agreement"),
        ),
        sentiment="NEUTRAL",
        earnings_date="Dec 22 AMC",
    ),
    # Unevaluable: no ignition evidence at all (no news, no volume ratio).
    DemoProfile(
        symbol="DEMO8",
        company="Demo Eight Health Inc.",
        sector="Healthcare",
        industry="Medical Devices",
        price=4.45,
        change_pct=9.0,
        rel_volume=None,
        avg_volume=600_000,
        float_shares=15_000_000,
        short_float_pct=18.0,
        short_ratio=4.5,
        borrow_fee=22.0,
        shortable_shares=300_000,
        shortable_indicator=2.0,
        headlines=(),
        sec_hours_ago=None,
        sentiment="UNKNOWN",
        earnings_date=None,
    ),
)

PROFILE_BY_SYMBOL: dict[str, DemoProfile] = {p.symbol: p for p in PROFILES}


def _bars(profile: DemoProfile, *, end: datetime | None = None) -> list[CurrentBar]:
    """A trailing one-minute series whose last close equals ``profile.price``."""
    end = end or _now().replace(second=0, microsecond=0)
    count = 40
    growth = 1.0 + profile.change_pct / 100.0
    step = growth ** (1.0 / count)
    first = profile.price / growth
    price = first
    bars: list[CurrentBar] = []
    for index in range(count):
        moment = end - timedelta(minutes=count + 1 - index)
        opened = price
        price = price * step
        bars.append(
            CurrentBar(
                timestamp_utc=moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
                open=round(opened, 4),
                high=round(price * 1.0015, 4),
                low=round(opened * 0.999, 4),
                close=round(price, 4),
            )
        )
    return bars


def _quote(profile: DemoProfile) -> QuoteTicks:
    ticks = QuoteTicks(symbol=profile.symbol, con_id=700_000 + PROFILES.index(profile))
    previous = profile.price / (1.0 + profile.change_pct / 100.0)
    ticks.prices = {
        "last": profile.price,
        "bid": round(profile.price - 0.01, 4),
        "ask": round(profile.price + 0.01, 4),
        "previous_close": round(previous, 4),
        "open": round(previous * 1.004, 4),
        "high": round(profile.price * 1.004, 4),
        "low": round(previous * 0.996, 4),
    }
    ticks.sizes["volume"] = float(int(profile.avg_volume * 0.55))
    if profile.shortable_shares is not None:
        ticks.sizes["shortable_shares"] = float(profile.shortable_shares)
    ticks.generics["shortable_indicator"] = float(profile.shortable_indicator)
    ticks.market_data_type = 3
    ticks.received_at = _iso(_now())
    return ticks


class GuidedDemoProvider:
    """Deterministic stand-in for ``LiveProvider``. No sockets, no failures."""

    def __init__(self, profiles: tuple[DemoProfile, ...] = PROFILES, *, budget: int = 60) -> None:
        self.profiles = profiles
        self.budget = budget
        self.discovery_calls = 0
        self.collect_calls: list[str] = []
        for name in STATUS_NAMES:
            setattr(self, f"{name}_status", CallStatus(name))
        self.connection_status.succeeded("Guided synthetic demo; no provider socket opened.")
        self.scanner_status.succeeded(f"{len(profiles)} fictional candidates.")

    def run_discovery(self, profile, *, limit: int | None = None) -> list[Any]:
        self.discovery_calls += 1
        if profile.scanner is None:
            self.scanner_status.failed("manual profile", ProviderCallState.NOT_CONFIGURED)
            return []
        rows = [
            ScannerRow(
                rank=index,
                con_id=700_000 + index,
                symbol=item.symbol,
                sec_type="STK",
                currency="USD",
                primary_exchange="NASDAQ",
                long_name=item.company,
            )
            for index, item in enumerate(self.profiles, start=1)
        ]
        cap = limit or (profile.scanner.number_of_rows if profile.scanner else len(rows))
        self.scanner_status.succeeded(f"{len(rows)} synthetic row(s).")
        return discovery_module.candidates_from_scanner(rows, profile.profile_id, limit=cap)

    def collect_symbol(self, symbol: str, *, want_quote: bool = True) -> SymbolCollection:
        self.collect_calls.append(symbol)
        profile = PROFILE_BY_SYMBOL.get(symbol)
        if profile is None:
            return SymbolCollection(
                symbol=symbol,
                reason="Not part of the guided synthetic demo universe.",
            )
        if self.budget <= 0:
            return SymbolCollection(
                symbol=symbol,
                reason="Refused by the guided demo pacing budget: 0 of 60 remain.",
            )
        self.budget -= 1
        self.historical_status.succeeded("Synthetic completed bars.")
        self.quote_status.succeeded("Synthetic delayed quote.")
        self.borrow_status.succeeded("Synthetic borrow observation.")
        return SymbolCollection(
            symbol=symbol,
            resolved=True,
            con_id=700_000 + self.profiles.index(profile),
            long_name=profile.company,
            primary_exchange="NASDAQ",
            currency="USD",
            bars=_bars(profile),
            quote=_quote(profile) if want_quote else None,
            borrow_fee_pct=profile.borrow_fee,
            retrieved_at=_iso(_now()),
        )

    def ensure_connected(self) -> None:
        self.connection_status.succeeded("Guided synthetic demo; no provider socket opened.")

    def close(self) -> None:
        self.connection_status.failed("Guided demo closed.", ProviderCallState.UNAVAILABLE)

    def pacing_state(self) -> dict[str, Any]:
        return {
            "remaining": max(0, self.budget),
            "limit": 60,
            "window_seconds": 600,
            "detail": f"{max(0, self.budget)} of 60 synthetic requests remain.",
        }

    def historical_budget_remaining(self) -> int:
        return max(0, int(self.budget))

    def statuses(self) -> list[dict[str, Any]]:
        return [
            {**getattr(self, f"{name}_status").as_dict(), "surface": name}
            for name in STATUS_NAMES
        ]

    def connection_info(self) -> dict[str, Any]:
        return {
            "status": "GUIDED_SYNTHETIC",
            "host": "not-a-socket",
            "port": None,
            "server_version": None,
            "provider_current_time": _iso(_now()),
        }

    def health_entries(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "Guided demo market data",
                "state": "AVAILABLE",
                "detail": "Deterministic synthetic prices and completed bars; no live provider contacted.",
            },
            {
                "name": "Guided demo news",
                "state": "AVAILABLE",
                "detail": "Invented headlines for presentation only; not a news feed.",
            },
            {
                "name": "Guided demo borrow",
                "state": "AVAILABLE",
                "detail": "Synthetic short interest and borrow observations.",
            },
        ]


class GuidedDemoFinvizProvider:
    """Finviz-shaped rows for the fictional universe."""

    configured = True

    def __init__(self, profiles: tuple[DemoProfile, ...] = PROFILES) -> None:
        self.profiles = profiles
        self.rows = {
            item.symbol: FinvizRow(
                ticker=item.symbol,
                company=item.company,
                sector=item.sector,
                industry=item.industry,
                country="USA",
                price=item.price,
                change_pct=item.change_pct,
                volume=int(item.avg_volume * 0.55),
                avg_volume=item.avg_volume,
                rel_volume=item.rel_volume,
                market_cap=item.market_cap,
                shares_outstanding=(item.float_shares or 0) * 1.25,
                float_shares=item.float_shares,
                short_float_pct=item.short_float_pct,
                short_ratio=item.short_ratio,
                earnings_date=item.earnings_date,
            )
            for item in profiles
        }
        self.cached_at = _iso(_now())

    def get_row(self, symbol: str) -> FinvizRow | None:
        return self.rows.get(symbol)

    def get_cached_rows(self) -> list[FinvizRow]:
        return list(self.rows.values())

    def get_news_for(self, symbol: str) -> list[dict[str, Any]]:
        return []

    def fetch_screener(self, force: bool = False) -> dict[str, Any]:
        self.cached_at = _iso(_now())
        return {"success": True, "rows": len(self.rows), "error": None}

    def fetch_news(self, force: bool = False) -> dict[str, Any]:
        return {"success": True, "count": 0, "error": None}

    def ensure_symbols(self, symbols: list[str]) -> dict[str, Any]:
        missing = [symbol for symbol in symbols if symbol not in self.rows]
        return {
            "requested": len(symbols),
            "missing_before": len(missing),
            "fetched": len(symbols) - len(missing),
            "errors": [],
        }

    def status(self) -> dict[str, Any]:
        return {
            "provider": "Guided Demo Finviz",
            "configured": True,
            "rows": len(self.rows),
            "fetched_at": self.cached_at,
        }


class GuidedDemoNewsProvider:
    """Invented headlines with deterministic timestamps."""

    configured = True

    def __init__(self, profiles: tuple[DemoProfile, ...] = PROFILES) -> None:
        self.profiles = profiles

    def fetch_news(self, symbol: str, force: bool = False) -> list[dict[str, Any]]:
        profile = PROFILE_BY_SYMBOL.get(symbol)
        if profile is None:
            return []
        now = _now()
        items: list[dict[str, Any]] = []
        for index, (hours_ago, headline) in enumerate(profile.headlines, start=1):
            published = now - timedelta(hours=hours_ago)
            items.append(
                {
                    "provider_news_id": f"guided:{symbol}:{index}",
                    "headline": headline,
                    "url": f"https://example.invalid/guided-demo/{symbol.lower()}/{index}",
                    "timestamp": _iso(published),
                    "retrieved_at": _iso(now),
                    "provider": "Guided Demo News",
                    "tickers": [symbol],
                    "synthetic": True,
                }
            )
        return items

    def status(self) -> dict[str, Any]:
        return {
            "provider": "Guided Demo News",
            "configured": True,
            "cached_symbols": sum(1 for item in self.profiles if item.headlines),
            "detail": "Invented demonstration headlines; not a live news feed.",
        }


class GuidedDemoSecProvider:
    """Filing-shaped catalyst evidence for a subset of the fictional universe."""

    configured = True

    def __init__(self, profiles: tuple[DemoProfile, ...] = PROFILES) -> None:
        self.profiles = profiles

    def has_recent_catalyst_filing(self, symbol: str) -> dict[str, Any]:
        profile = PROFILE_BY_SYMBOL.get(symbol)
        now = _now()
        if profile is None:
            return {
                "available": False,
                "catalyst_count": 0,
                "most_recent": None,
                "retrieved_at": _iso(now),
                "provider": "Guided Demo SEC",
                "synthetic": True,
            }
        if profile.sec_hours_ago is None:
            return {
                "available": False,
                "catalyst_count": 0,
                "most_recent": None,
                "retrieved_at": _iso(now),
                "provider": "Guided Demo SEC",
                "synthetic": True,
                "detail": "No synthetic catalyst filing in this scenario.",
            }
        filed_at = _iso(now - timedelta(hours=profile.sec_hours_ago))
        return {
            "available": True,
            "catalyst_count": 1,
            "most_recent": {
                "form": "8-K",
                "filed_at": filed_at,
                "accession_number": f"0000000000-26-{profile.symbol[-1].zfill(6)}",
                "title": "Current report",
            },
            "retrieved_at": _iso(now),
            "provider": "Guided Demo SEC",
            "synthetic": True,
        }

    def status(self) -> dict[str, Any]:
        return {
            "provider": "Guided Demo SEC",
            "configured": True,
            "detail": "Synthetic filing metadata for presentation only.",
        }


class GuidedDemoBorrowFeeProvider:
    """Synthetic annualized borrow fee keyed by fictional symbol."""

    configured = True

    def __init__(self, profiles: tuple[DemoProfile, ...] = PROFILES) -> None:
        self._cache = {item.symbol: float(item.borrow_fee) for item in profiles}

    def fetch(self, symbol: str) -> float | None:
        return self._cache.get(symbol)

    def refresh_for(self, symbol: str) -> float | None:
        return self._cache.get(symbol)

    def status(self) -> dict[str, Any]:
        return {
            "provider": "Guided Demo Borrow Fee",
            "configured": True,
            "cached_symbols": len(self._cache),
            "detail": "Synthetic annualized borrow fee; not a lending quote.",
        }


class GuidedDemoSentimentAnalyzer:
    """Deterministic headline labels so the sentiment surface is populated."""

    enabled = True
    model_id = "GUIDED_DEMO_SENTIMENT_V1"
    load_error = None

    def analyze_symbol(self, symbol: str, headlines: list[dict[str, Any]]) -> dict[str, Any]:
        profile = PROFILE_BY_SYMBOL.get(symbol)
        label = (profile.sentiment if profile is not None else "NEUTRAL").upper()
        if label == "UNKNOWN":
            label = "NEUTRAL"
        count = len(headlines)
        positive = count if label == "POSITIVE" else 0
        negative = count if label == "NEGATIVE" else 0
        neutral = count - positive - negative
        return {
            "dominant_label": label,
            "analyzed": count,
            "positive_count": positive,
            "neutral_count": neutral,
            "negative_count": negative,
            "evaluated_at": _iso(_now()),
            "model_id": self.model_id,
        }


def guided_demo_bundle(profiles: tuple[DemoProfile, ...] = PROFILES) -> ProviderBundle:
    return ProviderBundle(
        finviz=GuidedDemoFinvizProvider(profiles),
        news=GuidedDemoNewsProvider(profiles),
        sec=GuidedDemoSecProvider(profiles),
        borrow_fee=GuidedDemoBorrowFeeProvider(profiles),
        sentiment_analyzer=GuidedDemoSentimentAnalyzer(),
        configured_states={
            "finviz": "GUIDED_DEMO",
            "newsapi": "GUIDED_DEMO",
            "finnhub": "NOT_CONFIGURED",
            "sec_edgar": "GUIDED_DEMO",
        },
    )


def build_guided_demo_session(*, profiles: tuple[DemoProfile, ...] = PROFILES):
    """Seed a real ``ScreenerSession`` with the synthetic universe and refresh it once."""
    from .session_state import ScreenerSession

    provider = GuidedDemoProvider(profiles)
    session = ScreenerSession(
        provider=provider,
        external_providers=guided_demo_bundle(profiles),
        symbols_per_cycle=len(profiles),
        quote_refresh_s=3600,
        scanner_refresh_s=3600,
    )
    session.demo_mode = GUIDED_DEMO_SOURCE
    session.demo_notice = GUIDED_DEMO_NOTICE
    session.refresh_discovery()
    session.refresh_all(limit=len(profiles))
    session.last_discovery_at = _iso(_now())
    session.last_refresh_at = _iso(_now())
    return session


def demo_notice_for(session: Any) -> str | None:
    return GUIDED_DEMO_NOTICE if getattr(session, "demo_mode", None) == GUIDED_DEMO_SOURCE else None


__all__ = [
    "GUIDED_DEMO_ENV",
    "GUIDED_DEMO_NOTICE",
    "GUIDED_DEMO_SOURCE",
    "PROFILES",
    "build_guided_demo_session",
    "demo_notice_for",
    "guided_demo_bundle",
    "guided_demo_enabled",
]

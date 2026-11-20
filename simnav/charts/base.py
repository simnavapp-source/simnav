"""Chart model and provider interface."""

import re
from dataclasses import asdict, dataclass
from typing import List, Optional

import httpx

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 SimNav/0.1"
    ),
    "Accept": "text/html,application/xhtml+xml,application/pdf,*/*",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}

# Ordered list used to group charts in the UI.
CHART_TYPE_ORDER = [
    "ADC",
    "VAC",
    "SID",
    "STAR",
    "IAC",
    "AOC",
    "AGMC",
    "PDC",
    "APDC",
    "MIN",
    "OTHER",
]


def _clean_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text or "")


RUNWAY_TOKEN_RE = re.compile(r"\b(\d{2}[LRC]?)\b")


def extract_runway(name: str) -> str:
    """Return the runway end a chart belongs to, or "" if it is not a single one.

    Names such as "ILS M RWY 28R" or "3ARR 10R" yield "28R"/"10R". Charts that
    cover every runway ("AD 2 SBGR A", "RWY 10R/10L/28L/28R") return "" so the UI
    groups them at the category level instead.
    """
    if not name:
        return ""
    tokens = {
        match.group(1).upper()
        for match in RUNWAY_TOKEN_RE.finditer(name)
        if 1 <= int(match.group(1)[:2]) <= 36
    }
    if len(tokens) == 1:
        return tokens.pop()
    return ""


@dataclass
class Chart:
    """A single chart available for an airport.

    ``page`` is the 1-indexed page within the underlying PDF document. For a
    provider that bundles several charts into one file (e.g. Argentina's ANAC),
    the ``pages`` field carries the document's total page count and the service
    expands it into one ``Chart`` per page (all sharing ``url`` but with
    distinct ``page`` values).
    """

    id: str
    name: str
    type: str
    url: str
    source: str
    page: int = 1
    runway: str = ""
    pages: int = 1

    def to_dict(self) -> dict:
        return asdict(self)


class ChartProvider:
    """Base class for a chart source."""

    name = "base"
    label = "Provider"
    # When False, the service must not guess a runway from the chart title
    # (some states number charts instead of naming the runway).
    derive_runway = True

    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}

    @property
    def enabled(self) -> bool:
        return bool(self.config.get("enabled", True))

    def available(self) -> bool:
        """Whether the provider is configured well enough to be queried."""
        return self.enabled

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        raise NotImplementedError

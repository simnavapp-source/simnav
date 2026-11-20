"""Chart aggregation service."""

import asyncio
import re
from typing import List
from urllib.parse import urlparse

import httpx

from .base import CHART_TYPE_ORDER, Chart, ChartProvider, DEFAULT_HEADERS, extract_runway
from .catalog import DEFAULT_PATH, SourceCatalog
from .providers import (
    AfAcaaProvider,
    AISWebProvider,
    AimSgProvider,
    AimThProvider,
    AlAlbcontrolProvider,
    AmArmatsProvider,
    AnacArProvider,
    AsecnaAimProvider,
    AuAirservicesProvider,
    BaBhansaProvider,
    BdCaabProvider,
    BhCaaProvider,
    BmBaaProvider,
    BnDcaProvider,
    BsBansaProvider,
    ChartFoxProvider,
    ChileDgacProvider,
    CoAerocivilProvider,
    CocesnaProvider,
    CustomProvider,
    CuIaccProvider,
    CvAsaProvider,
    CzRlpProvider,
    DeDfsProvider,
    DkNaviairProvider,
    DoIdacProvider,
    DzSiaProvider,
    EbSkeyesProvider,
    EeEansProvider,
    EfAisProvider,
    EnAvinorProvider,
    EpPansaProvider,
    EsEnaireProvider,
    EsLfvProvider,
    FaCaaProvider,
    FAAProvider,
    FkCadProvider,
    FrSiaProvider,
    GeAirnavProvider,
    HkCadProvider,
    InAaiProvider,
    IsAviansProvider,
    KrKocaProvider,
    KwDgcaProvider,
    KyCiaaProvider,
    KzAnsProvider,
    LkAimsProvider,
    LoAustrocontrolProvider,
    LyCaaProvider,
    LpNavProvider,
    NaNcaaProvider,
    NpCaanProvider,
    NzAipProvider,
    OmCaaProvider,
    PaAacProvider,
    RsSmatsaProvider,
    RwRacProvider,
    MmDcaProvider,
    MnAisProvider,
    MoAacmProvider,
    MuCaaProvider,
    MvMnatsProvider,
    MyCaamProvider,
    QaCaaProvider,
    RoRomatsaProvider,
    HuHcProvider,
    LvLgsProvider,
    SkLpsProvider,
    ShAtnsProvider,
    SsScaaProvider,
    SyGacaProvider,
    TtCaaProvider,
    TnDcanspProvider,
    TlAactlProvider,
    TwCaaProvider,
    UkNatsProvider,
    VnVatmProvider,
    XkKansProvider,
)

PROVIDER_CLASSES = (
    AfAcaaProvider,
    AISWebProvider,
    FAAProvider,
    AnacArProvider,
    AsecnaAimProvider,
    AimSgProvider,
    AimThProvider,
    ChileDgacProvider,
    CoAerocivilProvider,
    CocesnaProvider,
    CuIaccProvider,
    CvAsaProvider,
    EsEnaireProvider,
    UkNatsProvider,
    AuAirservicesProvider,
    InAaiProvider,
    FrSiaProvider,
    NaNcaaProvider,
    NpCaanProvider,
    NzAipProvider,
    OmCaaProvider,
    PaAacProvider,
    LoAustrocontrolProvider,
    EpPansaProvider,
    FaCaaProvider,
    FkCadProvider,
    LpNavProvider,
    EbSkeyesProvider,
    EfAisProvider,
    EnAvinorProvider,
    EsLfvProvider,
    EeEansProvider,
    CuIaccProvider,
    CvAsaProvider,
    CzRlpProvider,
    DeDfsProvider,
    DkNaviairProvider,
    DoIdacProvider,
    DzSiaProvider,
    SkLpsProvider,
    ShAtnsProvider,
    SsScaaProvider,
    SyGacaProvider,
    TtCaaProvider,
    TnDcanspProvider,
    TlAactlProvider,
    TwCaaProvider,
    VnVatmProvider,
    HuHcProvider,
    LvLgsProvider,
    KzAnsProvider,
    LkAimsProvider,
    GeAirnavProvider,
    LyCaaProvider,
    BaBhansaProvider,
    BdCaabProvider,
    BhCaaProvider,
    BmBaaProvider,
    BnDcaProvider,
    BsBansaProvider,
    AlAlbcontrolProvider,
    KrKocaProvider,
    KwDgcaProvider,
    KyCiaaProvider,
    HkCadProvider,
    IsAviansProvider,
    RsSmatsaProvider,
    RwRacProvider,
    MmDcaProvider,
    NaNcaaProvider,
    MnAisProvider,
    MoAacmProvider,
    MuCaaProvider,
    MvMnatsProvider,
    MyCaamProvider,
    QaCaaProvider,
    RoRomatsaProvider,
    XkKansProvider,
    AmArmatsProvider,
    ChartFoxProvider,
    CvAsaProvider,
    CustomProvider,
)


PAGE_SUFFIX_RE = re.compile(r" - pág\. \d+/\d+$")


def _order_index(chart_type: str) -> int:
    try:
        return CHART_TYPE_ORDER.index(chart_type.upper())
    except ValueError:
        return len(CHART_TYPE_ORDER)


def _explode(chart: Chart) -> List[Chart]:
    """Expand a multi-chart PDF bundle into one chart entry per page.

    Providers that publish every plate of a section inside a single PDF set
    ``pages`` to the document's page count. Each page then becomes its own
    ``Chart`` (same ``url``, distinct ``page``) so the UI can list and open them
    individually; the proxy extracts the requested page on demand.
    """
    if chart.pages <= 1:
        return [chart]
    expanded: List[Chart] = []
    for page in range(1, chart.pages + 1):
        expanded.append(
            Chart(
                id=f"{chart.id}-p{page}",
                name=f"{chart.name} - pág. {page}/{chart.pages}",
                type=chart.type,
                url=chart.url,
                source=chart.source,
                page=page,
                runway=chart.runway,
                pages=1,
            )
        )
    return expanded


class ChartService:
    def __init__(self, config):
        self.config = config
        self.timeout = float(config.get("charts", {}).get("timeout_s", 15))
        self.providers: List[ChartProvider] = []
        self._build_providers()
        self.catalog = SourceCatalog(
            config.get("charts", {}).get("catalog_path", DEFAULT_PATH)
        )

    def _build_providers(self):
        charts_cfg = self.config.get("charts", {})
        self.providers = []
        for cls in PROVIDER_CLASSES:
            sub = charts_cfg.get(cls.name) or {}
            if not isinstance(sub, dict):
                sub = {}
            self.providers.append(cls(sub))
        proxy = charts_cfg.get("proxy") or {}
        self.proxy_enabled = bool(proxy.get("enabled", True))
        self.allow = [host.lower() for host in proxy.get("allow", [])]
        raw_headers = proxy.get("headers") or {}
        self.proxy_headers = {
            str(host).lower(): dict(headers)
            for host, headers in raw_headers.items()
            if isinstance(headers, dict)
        }

    def refresh(self, config=None):
        if config is not None:
            self.config = config
            self.catalog = SourceCatalog(
                config.get("charts", {}).get("catalog_path", DEFAULT_PATH)
            )
        self._build_providers()

    def catalog_summary(self) -> dict:
        return self.catalog.summary()

    def provider_status(self) -> list:
        return [
            {"name": p.name, "label": p.label, "enabled": p.enabled, "available": p.available()}
            for p in self.providers
        ]

    def provider(self, name: str):
        for p in self.providers:
            if p.name == name:
                return p
        return None

    async def _safe(self, provider, client, icao):
        try:
            return await provider.fetch(client, icao)
        except Exception:
            return []

    async def get(self, icao: str) -> List[Chart]:
        icao = (icao or "").strip().upper()
        if len(icao) < 3:
            return []
        active = [p for p in self.providers if p.available()]
        if not active:
            return []
        async with httpx.AsyncClient(
            timeout=self.timeout, headers=DEFAULT_HEADERS, follow_redirects=True
        ) as client:
            gathered = await asyncio.gather(
                *(self._safe(p, client, icao) for p in active), return_exceptions=True
            )
        charts: List[Chart] = []
        seen = set()
        for result in gathered:
            if isinstance(result, Exception) or not result:
                continue
            for chart in result:
                for expanded in _explode(chart):
                    key = (expanded.url, expanded.page)
                    if key in seen:
                        continue
                    seen.add(key)
                    charts.append(expanded)
        providers = {p.name: p for p in self.providers}
        for chart in charts:
            if chart.runway:
                continue
            provider = providers.get(chart.source)
            if provider is None or getattr(provider, "derive_runway", True):
                chart.runway = extract_runway(chart.name)
        charts.sort(
            key=lambda c: (
                _order_index(c.type),
                PAGE_SUFFIX_RE.sub("", c.name).upper(),
                c.page,
            )
        )
        return charts

    def url_allowed(self, url: str) -> bool:
        if not self.proxy_enabled:
            return False
        try:
            parsed = urlparse(url)
        except ValueError:
            return False
        if parsed.scheme not in ("http", "https"):
            return False
        host = (parsed.hostname or "").lower()
        if not host:
            return False
        for allowed in self.allow:
            if host == allowed or host.endswith("." + allowed):
                return True
        return False

    def headers_for(self, url: str) -> dict:
        """Extra request headers a host requires (e.g. an AIP gate cookie).

        Some publishers (New Zealand's AIP) gate every asset behind a
        click-through disclaimer cookie. The proxy fetches each file fresh, so
        those headers are injected from ``charts.proxy.headers`` keyed by host.
        """
        try:
            host = (urlparse(url).hostname or "").lower()
        except ValueError:
            return {}
        for known, headers in self.proxy_headers.items():
            if host == known or host.endswith("." + known):
                return dict(headers)
        return {}

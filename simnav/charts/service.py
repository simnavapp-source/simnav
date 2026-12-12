"""Chart aggregation service."""

import asyncio
import re
import time
from typing import List
from urllib.parse import urlparse

import httpx

from .. import paths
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
    BtDoatProvider,
    ByBanProvider,
    CaCacProvider,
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
    EcDgacIfis3Provider,
    EeEansProvider,
    EfAisProvider,
    EiAirnavProvider,
    EnAvinorProvider,
    EpPansaProvider,
    EsEnaireProvider,
    EsLfvProvider,
    MkMnavProvider,
    SiAimProvider,
    FaCaaProvider,
    FAAProvider,
    FkCadProvider,
    FrSiaProvider,
    GeAirnavProvider,
    HkCadProvider,
    InAaiProvider,
    IsAviansProvider,
    KgAnspProvider,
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
    OpenNavProvider,
    PaAacProvider,
    PyDinacProvider,
    RsSmatsaProvider,
    RwRacProvider,
    SaSansProvider,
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
    TmCaicaProvider,
    TwCaaProvider,
    UkNatsProvider,
    UyDinaciaProvider,
    VnVatmProvider,
    VuAipProvider,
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
    ByBanProvider,
    CaCacProvider,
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
    VuAipProvider,
    OpenNavProvider,
    PaAacProvider,
    PyDinacProvider,
    LoAustrocontrolProvider,
    EpPansaProvider,
    FaCaaProvider,
    FkCadProvider,
    LpNavProvider,
    EbSkeyesProvider,
    EfAisProvider,
    EiAirnavProvider,
    EnAvinorProvider,
    EsLfvProvider,
    MkMnavProvider,
    SiAimProvider,
    EeEansProvider,
    CuIaccProvider,
    CvAsaProvider,
    CzRlpProvider,
    DeDfsProvider,
    DkNaviairProvider,
    DoIdacProvider,
    DzSiaProvider,
    EcDgacIfis3Provider,
    SkLpsProvider,
    ShAtnsProvider,
    SsScaaProvider,
    SyGacaProvider,
    TtCaaProvider,
    TnDcanspProvider,
    TlAactlProvider,
    TmCaicaProvider,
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
    BtDoatProvider,
    AlAlbcontrolProvider,
    KgAnspProvider,
    KrKocaProvider,
    KwDgcaProvider,
    KyCiaaProvider,
    HkCadProvider,
    IsAviansProvider,
    RsSmatsaProvider,
    RwRacProvider,
    SaSansProvider,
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
    UyDinaciaProvider,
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


def _catalog_path(config):
    """Caminho do catálogo: configurado pelo usuário ou o que acompanha o app."""
    configured = str((config.get("charts") or {}).get("catalog_path") or "").strip()
    if configured:
        return configured
    return str(paths.resource_path(DEFAULT_PATH))


class ChartService:
    def __init__(self, config):
        self.config = config
        self.timeout = float(config.get("charts", {}).get("timeout_s", 15))
        self.cache_seconds = float(config.get("charts", {}).get("cache_seconds", 600))
        self._cache: dict = {}
        self.providers: List[ChartProvider] = []
        self._build_providers()
        self.catalog = SourceCatalog(_catalog_path(config))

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
        # config.json holds the approved five flight profiles and keeps its own
        # proxy allow-list. Merge the authoritative defaults so newly validated
        # official sources remain reachable without rewriting that file.
        from ..config import DEFAULT_CONFIG

        default_allow = (
            DEFAULT_CONFIG.get("charts", {}).get("proxy", {}).get("allow", []) or []
        )
        self.allow = sorted(
            {host.lower() for host in (proxy.get("allow", []) or [])}
            | {host.lower() for host in default_allow}
        )
        default_proxy = DEFAULT_CONFIG.get("charts", {}).get("proxy", {}) or {}
        default_headers = default_proxy.get("headers") or {}
        raw_headers = proxy.get("headers") or {}

        def _normalise(mapping):
            return {
                str(host).lower(): dict(headers)
                for host, headers in mapping.items()
                if isinstance(headers, dict)
            }

        configured = _normalise(raw_headers)
        defaults = _normalise(default_headers)
        # The approved config.json keeps its own proxy headers and predates
        # newer official sources. Merge the authoritative defaults per host so
        # a refreshed gate cookie/header reaches the proxy without rewriting
        # that file; defaults win for headers they define, while extra
        # configured headers for other hosts are preserved.
        self.proxy_headers = {
            host: {**configured.get(host, {}), **defaults.get(host, {})}
            for host in set(configured) | set(defaults)
        }

    def refresh(self, config=None):
        if config is not None:
            self.config = config
            self.catalog = SourceCatalog(_catalog_path(config))
            self.cache_seconds = float(config.get("charts", {}).get("cache_seconds", 600))
        self._cache.clear()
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
        # Nenhum provedor pode segurar /api/charts indefinidamente: alguns
        # portais oficiais baixam bundles grandes ou ficam inacessíveis. O
        # tempo limite por provedor mantém a lista de cartas previsível;
        # o plano do usuário nunca depende dessa chamada.
        try:
            result = await asyncio.wait_for(
                provider.fetch(client, icao), timeout=self.timeout
            )
            return result, True
        except Exception:
            return [], False

    async def get(self, icao: str) -> List[Chart]:
        icao = (icao or "").strip().upper()
        if len(icao) < 3:
            return []
        cached = self._cache.get(icao)
        if cached and (time.time() - cached[0]) < cached[2]:
            return list(cached[1])
        active = [p for p in self.providers if p.available()]
        if not active:
            return []
        # Some official AIP portals ship an incomplete certificate chain; the
        # existing providers already use verify=False for the same reason.
        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers=DEFAULT_HEADERS,
            follow_redirects=True,
            verify=False,
        ) as client:
            gathered = await asyncio.gather(
                *(self._safe(p, client, icao) for p in active)
            )
        timed_out = any(not ok for _, ok in gathered)
        charts: List[Chart] = []
        seen = set()
        for result, ok in gathered:
            if not ok or not result:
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
        # Se algum provedor estourou o tempo, guarda a lista parcial por apenas
        # 60 s: o piloto recebe o que já existe e a próxima abertura tenta de
        # novo, em vez de congelar a lista por 10 minutos.
        ttl = min(self.cache_seconds, 60.0) if timed_out else self.cache_seconds
        self._cache[icao] = (time.time(), charts, ttl)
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

"""ChartFox provider — worldwide charts (requires ChartFox API access).

ChartFox's public API needs an OAuth 2.0 token obtained through VATSIM, or a
personal access token assigned to an organisation. Once authenticated, charts
are listed through the grouped endpoint::

    GET /v2/airports/{icao}/charts/grouped

The response's ``data`` is a list of groups, each group being an object whose
values are individual chart records (``id``, ``name``, ``type`` ...), paginated
via ``meta.next_page_url``. The real document URL is resolved on demand from
``GET /v2/charts/{id}``; SimNav serves it through ``/api/chartfox/chart/{id}``
so the token never reaches the browser.
"""

from typing import List, Optional

import httpx

from ..base import Chart, ChartProvider
from ..chartfox_auth import ChartFoxAuth

# ChartFox "type" integer -> SimNav chart type.
# 0 unknown, 1 general, 2 textual, 3 ground layout, 4 SID, 5 STAR, 6 approach,
# 7 transition, 99 briefing
CHARTFOX_TYPES = {
    1: "OTHER",
    2: "OTHER",
    3: "ADC",
    4: "SID",
    5: "STAR",
    6: "IAC",
    7: "IAC",
    99: "OTHER",
}


def _as_int(value) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _iter_charts(payload):
    if not isinstance(payload, dict):
        return
    for group in payload.get("data") or []:
        if isinstance(group, dict):
            yield from group.values()
        elif isinstance(group, list):
            yield from group


class ChartFoxProvider(ChartProvider):
    name = "chartfox"
    label = "ChartFox (mundial)"

    def __init__(self, config=None):
        super().__init__(config)
        self.base = self.config.get("base", "https://api.chartfox.org").rstrip("/")
        self.auth = ChartFoxAuth(self.config)

    def available(self) -> bool:
        return self.enabled and self.auth.authenticated()

    def _to_chart(self, icao: str, item) -> Optional[Chart]:
        if not isinstance(item, dict):
            return None
        chart_id = item.get("id")
        if chart_id is None:
            return None
        name = item.get("name") or item.get("code") or str(chart_id)
        chart_type = CHARTFOX_TYPES.get(_as_int(item.get("type")), "OTHER")
        return Chart(
            id=str(chart_id),
            name=str(name),
            type=chart_type,
            url=f"/api/chartfox/chart/{chart_id}",
            source="chartfox",
        )

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.available():
            return []
        charts: List[Chart] = []
        url = f"{self.base}/v2/airports/{icao}/charts/grouped"
        seen_urls = set()
        while url and url not in seen_urls:
            seen_urls.add(url)
            payload = await self.auth.get_json(client, url)
            if not isinstance(payload, dict):
                break
            for item in _iter_charts(payload):
                chart = self._to_chart(icao, item)
                if chart:
                    charts.append(chart)
            url = ((payload.get("meta") or {}).get("next_page_url")) or ""
        return charts

    async def resolve_url(self, client: httpx.AsyncClient, chart_id: str) -> str:
        payload = await self.auth.get_json(client, f"{self.base}/v2/charts/{chart_id}")
        if isinstance(payload, dict):
            return payload.get("url") or ""
        return ""

"""CAAT (Thailand) eAIP chart provider.

The Civil Aviation Authority of Thailand publishes its AIP as an eAIP HTML
package at ``aip.caat.or.th``. The landing page lists every AIRAC package as a
link such as ``2026-10-01-AIRAC/html/index-en-GB.html``; the effective package
is the newest one whose date is not in the future.

Aerodrome pages live under ``html/eAIP`` using a dot separator::

    …/html/eAIP/VT-AD-2.VTBS-en-GB.html

and reference their charts as ``../../graphics/<id>.pdf`` (the description cell
carries the chart title, so the type is inferred by keyword). Chart parsing is
shared with the other eAIPs through
:class:`~simnav.charts.providers.eaip.EAIPProvider`.
"""

import re
from datetime import date
from typing import Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS
from .eaip import EAIPProvider

INDEX_URL = "https://aip.caat.or.th/"
PACKAGE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})-AIRAC/html/index-en-GB\.html")


class AimThProvider(EAIPProvider):
    name = "aim_th"
    label = "AIP Tailândia (CAAT)"
    country_tag = "VT"
    ad_glue = "."

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = self.config.get("index_url", INDEX_URL)
        self.root_ttl = float(self.config.get("cache_seconds", 3600))

    def supports(self, icao: str) -> bool:
        return icao.upper().startswith("VT")

    def _effective(self, packages) -> Optional[str]:
        if not packages:
            return None
        today = date.today().isoformat()
        eligible = [p for p in packages if p <= today]
        return max(eligible) if eligible else max(packages)

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        chosen = self._effective(sorted(set(PACKAGE_RE.findall(response.text))))
        if not chosen:
            return None
        return urljoin(self.index_url, f"{chosen}-AIRAC/html/index-en-GB.html")

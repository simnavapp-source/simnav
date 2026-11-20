"""AIM-SG (Singapore) eAIP chart provider.

The Civil Aviation Authority of Singapore publishes its AIP as an eAIP HTML
package at ``aim-sg.caas.gov.sg/aip/``. The AIP landing page links the current
AIRAC package, e.g.::

    /aim-content/uploads/aip/15-OCT-2026/AIP/2026-09-03-000000/html/index-en-GB.html

Every aerodrome then has its own AD 2 page under ``html/eAIP``::

    …/html/eAIP/SG-AD-2-WSSS-en-GB.html

whose table rows pair a chart description with an ``../../pdf/…`` link. The
package path changes every AIRAC cycle, so the root is discovered from the AIP
landing page and cached. Chart parsing is shared with the other eAIPs through
:class:`~simnav.charts.providers.eaip.EAIPProvider`.
"""

import re
from typing import Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS
from .eaip import EAIPProvider

INDEX_URL = "https://aim-sg.caas.gov.sg/aip/"
ROOT_RE = re.compile(
    r"/aim-content/uploads/aip/[^\"']+?/html/index-en-GB\.html", re.IGNORECASE
)


class AimSgProvider(EAIPProvider):
    name = "aim_sg"
    label = "AIP Singapura (AIM-SG)"
    country_tag = "SG"

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = self.config.get("index_url", INDEX_URL)
        self.root_ttl = float(self.config.get("cache_seconds", 3600))

    def supports(self, icao: str) -> bool:
        return icao.upper().startswith("WS")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        match = ROOT_RE.search(response.text)
        if not match:
            return None
        return urljoin(self.index_url, match.group(0))

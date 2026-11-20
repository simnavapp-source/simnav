"""Albania charts (Albcontrol eAIP).

Albcontrol publishes the Albanian AIP as an ICAO-standard eAIP HTML package.
The public page ``https://www.albcontrol.al/aip/`` lists the editions as
``.../al/aip/<DD-MMM-YYYY>-A/<YYYY-MM-DD>-AIRAC/html``; each contains
``eAIP/LA-menu-en-GB.html``.

AD 2 pages use a dot glue (``LA-AD-2.<ICAO>-en-GB.html``) and follow the same
two-row layout as Kazakhstan and Bosnia: the description is in one row and the
PDF link (with a hashed file name) in the next, so the parser from
:mod:`kz_ans` is reused. Only a browser ``User-Agent`` is required.
"""

import re
from datetime import datetime
from typing import Optional

import httpx

from ..base import DEFAULT_HEADERS
from .kz_ans import KzAnsProvider

INDEX_URL = "https://www.albcontrol.al/aip/"
EDITION_RE = re.compile(
    r"(?P<url>https://www\.albcontrol\.al/al/aip/[^\"']*?(?P<date>\d{4}-\d{2}-\d{2})-AIRAC/html)"
)


class AlAlbcontrolProvider(KzAnsProvider):
    name = "al_albcontrol"
    label = "AIP Albania (Albcontrol)"
    country_tag = "LA"
    AD_SECTION = "AD-2"
    ad_glue = "."
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("LA")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        response = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=45
        )
        if response.status_code != 200:
            return None
        today = datetime.now().date()
        best = ""
        best_date = None
        for match in EDITION_RE.finditer(response.text):
            stamp = match.group("date")
            try:
                eff = datetime.strptime(stamp, "%Y-%m-%d").date()
            except ValueError:
                continue
            if eff > today:
                continue
            if best_date is None or eff > best_date:
                best_date, best = eff, match.group("url")
        if not best:
            return None
        return best.rstrip("/") + "/"

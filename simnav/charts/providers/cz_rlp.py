"""Czechia charts (ŘLP / AIM eAIP).

The Czech AIP is published as an ICAO-standard eAIS HTML package by ŘLP under::

    https://aim.rlp.cz/eaip/html/

Its English entry page is ``index-en-GB.html`` (the online package defaults to
the Czech ``index-cz-CZ.html``). Each aerodrome has a page
``eAIP/LK-AD-2.<ICAO>-en-GB.html`` and the charts are PDFs whose descriptive
names carry no type token (``a2-pr-adc.pdf``), so the chart type is derived from
the table description via :func:`eaip.classify`.

Only the browser ``User-Agent`` from ``DEFAULT_HEADERS`` is required.
"""

from typing import Optional

import httpx

from .eaip import EAIPProvider

HTML_ROOT = "https://aim.rlp.cz/eaip/html/"


class CzRlpProvider(EAIPProvider):
    name = "cz_rlp"
    label = "AIP Czechia (ŘLP)"
    country_tag = "LK"
    AD_SECTION = "AD-2"
    ad_glue = "."

    def __init__(self, config=None):
        super().__init__(config)
        self.html_root = str(self.config.get("html_root") or HTML_ROOT)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("LK")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        return self.html_root

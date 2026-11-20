"""Custom chart provider driven entirely by configuration.

Supports two forms, both optional:

``templates``: URL templates expanded for every requested airport, e.g.::

    "templates": [
      {"name": "AIP {icao} (openAIP)", "type": "OTHER",
       "url": "https://www.openaip.net/airports/{icao_lower}"}
    ]

Placeholders: ``{icao}``, ``{icao_lower}``, ``{icao_numeric}`` (trailing digits
stripped) and ``{type}``.

``by_icao``: a direct map of ICAO to a list of explicit chart entries::

    "by_icao": {
      "SBGR": [{"name": "Aerodrome", "type": "ADC",
                "url": "https://example.com/sbgr_ad.pdf"}]
    }
"""

from typing import List

import httpx

from ..base import Chart, ChartProvider


def _expand(template: str, icao: str) -> str:
    return (
        template.replace("{icao}", icao)
        .replace("{icao_lower}", icao.lower())
        .replace("{icao_numeric}", icao[:4])
        .replace("{type}", "chart")
    )


class CustomProvider(ChartProvider):
    name = "custom"
    label = "Personalizado"

    def available(self) -> bool:
        templates = self.config.get("templates") or []
        by_icao = self.config.get("by_icao") or {}
        return self.enabled and bool(templates or by_icao)

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = icao.upper()
        charts: List[Chart] = []
        by_icao = self.config.get("by_icao") or {}
        for index, item in enumerate(by_icao.get(icao, [])):
            if isinstance(item, str):
                item = {"url": item}
            url = item.get("url")
            if not url:
                continue
            charts.append(
                Chart(
                    id=str(item.get("id") or f"custom-{icao}-{index}"),
                    name=str(item.get("name") or url.rsplit("/", 1)[-1]),
                    type=str(item.get("type") or "OTHER").upper(),
                    url=url,
                    source="custom",
                )
            )
        for index, item in enumerate(self.config.get("templates") or []):
            if not isinstance(item, dict) or not item.get("url"):
                continue
            charts.append(
                Chart(
                    id=f"custom-tpl-{icao}-{index}",
                    name=str(item.get("name") or icao).replace("{icao}", icao),
                    type=str(item.get("type") or "OTHER").upper(),
                    url=_expand(str(item["url"]), icao),
                    source="custom",
                )
            )
        return charts

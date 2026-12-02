"""Worldwide chart-source catalog (project doc section 6.2).

A persistent, data-driven registry of the countries/territories covered by the
project. Each entry records: authority, official portal, chart types, the
connector that fetches charts, whether authentication is required, usage
restrictions, update cycle, last verification date and integration status
(``available``, ``partial``, ``cataloged``, ``unavailable``, ``not_verified``).

``cataloged`` means the official portal was verified as free/public but no
connector has been implemented yet — entries use ``"connector": "none"``.

New countries are added by editing ``catalog/sources.json`` and implementing a
connector — without touching the application core.
"""

import json
from pathlib import Path
from typing import List, Optional

STATUSES = ("available", "partial", "cataloged", "unavailable", "not_verified")

REQUIRED_FIELDS = ("code", "name", "authority", "portal", "connector", "status")

DEFAULT_PATH = "catalog/sources.json"


class CatalogError(ValueError):
    """Raised when the catalog file is malformed."""


class SourceCatalog:
    def __init__(self, path: str = DEFAULT_PATH):
        self.path = Path(path)
        self._data = None

    def load(self, force: bool = False) -> dict:
        if self._data is not None and not force:
            return self._data
        if not self.path.is_file():
            self._data = {"version": 1, "countries": []}
            return self._data
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            raise CatalogError(f"cannot read catalog {self.path}: {exc}") from exc
        self.validate(data)
        self._data = data
        return data

    @staticmethod
    def validate(data: dict):
        if not isinstance(data, dict):
            raise CatalogError("catalog root must be an object")
        countries = data.get("countries")
        if not isinstance(countries, list):
            raise CatalogError("catalog: 'countries' must be a list")
        seen = set()
        for entry in countries:
            if not isinstance(entry, dict):
                raise CatalogError("catalog: each country entry must be an object")
            for field in REQUIRED_FIELDS:
                if not entry.get(field):
                    raise CatalogError(
                        f"catalog: entry missing required field '{field}': {entry!r}"
                    )
            if entry["status"] not in STATUSES:
                raise CatalogError(
                    f"catalog: invalid status '{entry['status']}' for {entry['code']}"
                )
            prefixes = entry.get("icao_prefixes") or []
            if not isinstance(prefixes, list):
                raise CatalogError(
                    f"catalog: 'icao_prefixes' must be a list for {entry['code']}"
                )
            code = entry["code"]
            if code in seen:
                raise CatalogError(f"catalog: duplicate country code {code}")
            seen.add(code)

    def countries(self) -> List[dict]:
        return list(self.load().get("countries", []))

    def summary(self) -> dict:
        data = self.load()
        counts = {status: 0 for status in STATUSES}
        countries = self.countries()
        for entry in countries:
            status = entry.get("status")
            if status in counts:
                counts[status] += 1
        return {
            "version": data.get("version", 1),
            "description": data.get("description", ""),
            "statuses": data.get("statuses", {}),
            "counts": counts,
            "countries": countries,
        }

    def for_icao(self, icao: str) -> Optional[dict]:
        """Return the catalog entry that covers the given ICAO ident, if any.

        Longest matching ICAO prefix wins (so ``SBGR`` matches the ``S``
        prefix entry of Brazil). Entries may list exact aerodrome idents in
        ``icao_airports`` to disambiguate states that share an ICAO prefix
        (e.g. Sudan and South Sudan both use ``HS``).
        """
        icao = (icao or "").strip().upper()
        if len(icao) < 3:
            return None
        for entry in self.countries():
            idents = entry.get("icao_airports") or []
            if any(icao == str(ident).upper() for ident in idents):
                return entry
        best_prefix = ""
        best_entry = None
        matches = []
        for entry in self.countries():
            for prefix in entry.get("icao_prefixes") or []:
                prefix = str(prefix).upper()
                if prefix and icao.startswith(prefix):
                    matches.append((len(prefix), entry))
        if not matches:
            return None
        longest = max(length for length, _entry in matches)
        candidates = [entry for length, entry in matches if length == longest]
        # When two states share the longest prefix, prefer the catch-all entry
        # (no exact ``icao_airports`` list) so the smaller state's explicit
        # idents do not steal the neighbour's aerodromes. Example: FMCH/FMCI/
        # FMCV belong to Comoros, while the remaining FM* idents are Madagascar;
        # HS* follows the same rule for Sudan/South Sudan.
        for entry in candidates:
            if not (entry.get("icao_airports") or []):
                return entry
        return candidates[0]

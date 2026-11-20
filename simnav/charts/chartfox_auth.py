"""ChartFox authentication (OAuth 2.0 Authorization Code + PKCE) and API client.

ChartFox's public API lives at ``https://api.chartfox.org`` and requires either
an OAuth 2.0 access token (obtained through VATSIM login) or a personal access
token issued to an organisation. The desktop client (AviTab) uses PKCE, so no
client secret is needed — but a registered ``client_id`` is.

Relevant endpoints (mirrors AviTab's libchartfox):

* ``GET  /oauth/authorize`` ... ``?response_type=code`` PKCE challenge
* ``POST /oauth/token`` ........ exchange code / refresh token
* ``GET  /v2/airports`` ........ auth probe
* ``GET  /v2/airports/{icao}/charts/grouped``
* ``GET  /v2/charts/{id}`` ..... resolves the real chart URL + georefs
"""

import base64
import hashlib
import json
import secrets
from pathlib import Path
from urllib.parse import urlencode

import httpx

DEFAULT_BASE = "https://api.chartfox.org"
DEFAULT_SCOPES = "charts:index charts:view charts:geos charts:files airports:view"


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def pkce_pair() -> tuple:
    """Return ``(verifier, challenge)`` for the S256 PKCE method."""
    verifier = b64url(secrets.token_bytes(32))
    challenge = b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


# Single-flight pending authorization keyed by state. Kept at module level so it
# survives provider rebuilds (config saves refresh the provider instances).
_PENDING = {}


class ChartFoxAuth:
    def __init__(self, config: dict = None):
        config = config or {}
        self.client_id = (config.get("client_id") or "").strip()
        self.base = (config.get("base") or DEFAULT_BASE).rstrip("/")
        self.scopes = (config.get("scopes") or DEFAULT_SCOPES).strip()
        self.redirect_uri = (
            config.get("redirect_uri") or "http://127.0.0.1:8000/chartfox/callback"
        ).strip()
        self.token_path = Path(config.get("token_path") or "cache/chartfox_token.json")
        self.access_token = ""
        self.refresh_token = ""
        self._load()

    # ---- token persistence -------------------------------------------------
    def _load(self):
        try:
            data = json.loads(self.token_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        self.access_token = data.get("access_token") or ""
        self.refresh_token = data.get("refresh_token") or ""

    def _save(self):
        try:
            self.token_path.parent.mkdir(parents=True, exist_ok=True)
            self.token_path.write_text(
                json.dumps(
                    {
                        "access_token": self.access_token,
                        "refresh_token": self.refresh_token,
                    }
                ),
                encoding="utf-8",
            )
        except OSError:
            pass

    # ---- state -------------------------------------------------------------
    def configured(self) -> bool:
        return bool(self.client_id)

    def authenticated(self) -> bool:
        return bool(self.access_token)

    def set_token(self, token: str):
        self.access_token = (token or "").strip()
        self._save()

    def logout(self):
        self.access_token = ""
        self.refresh_token = ""
        try:
            self.token_path.unlink()
        except OSError:
            pass

    def status(self) -> dict:
        return {
            "configured": self.configured(),
            "authenticated": self.authenticated(),
            "redirect_uri": self.redirect_uri,
            "base": self.base,
        }

    # ---- OAuth -------------------------------------------------------------
    def start_login(self) -> str:
        if not self.client_id:
            raise RuntimeError("client_id do ChartFox não configurado")
        verifier, challenge = pkce_pair()
        state = b64url(secrets.token_bytes(8))
        _PENDING.clear()
        _PENDING[state] = verifier
        params = {
            "response_type": "code",
            "client_id": self.client_id,
            "scope": self.scopes,
            "redirect_uri": self.redirect_uri,
            "state": state,
            "code_challenge_method": "S256",
            "code_challenge": challenge,
        }
        return f"{self.base}/oauth/authorize?{urlencode(params)}"

    async def handle_callback(self, code: str, state: str, client=None) -> bool:
        if not code:
            raise RuntimeError("código de autorização ausente")
        verifier = _PENDING.pop(state, None)
        if not verifier:
            raise RuntimeError("estado OAuth inválido ou expirado")
        data = {
            "grant_type": "authorization_code",
            "code": code,
            "code_verifier": verifier,
            "redirect_uri": self.redirect_uri,
            "client_id": self.client_id,
        }
        own = client is None
        client = client or httpx.AsyncClient(timeout=30, follow_redirects=True)
        try:
            response = await client.post(f"{self.base}/oauth/token", data=data)
            if response.status_code != 200:
                raise RuntimeError(f"falha ao trocar o código ({response.status_code})")
            payload = response.json()
        finally:
            if own:
                await client.aclose()
        self.access_token = payload.get("access_token") or ""
        self.refresh_token = payload.get("refresh_token") or ""
        self._save()
        return bool(self.access_token)

    async def _refresh(self, client) -> bool:
        if not self.refresh_token:
            return False
        data = {
            "grant_type": "refresh_token",
            "refresh_token": self.refresh_token,
            "client_id": self.client_id,
        }
        try:
            response = await client.post(f"{self.base}/oauth/token", data=data)
        except httpx.HTTPError:
            return False
        if response.status_code != 200:
            return False
        try:
            payload = response.json()
        except ValueError:
            return False
        self.access_token = payload.get("access_token") or self.access_token
        self.refresh_token = payload.get("refresh_token") or self.refresh_token
        self._save()
        return True

    # ---- API ---------------------------------------------------------------
    async def request(self, client: httpx.AsyncClient, url: str, method: str = "GET"):
        headers = {"Authorization": f"Bearer {self.access_token}"}
        response = await client.request(method, url, headers=headers, follow_redirects=True)
        if response.status_code in (401, 403) and await self._refresh(client):
            headers = {"Authorization": f"Bearer {self.access_token}"}
            response = await client.request(method, url, headers=headers, follow_redirects=True)
        return response

    async def get_json(self, client: httpx.AsyncClient, url: str):
        try:
            response = await self.request(client, url)
        except httpx.HTTPError:
            return None
        if response.status_code != 200:
            return None
        try:
            return response.json()
        except ValueError:
            return None

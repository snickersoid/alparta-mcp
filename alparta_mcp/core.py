"""ALPARTA MCP: thin layer over the REST API (https://api.alparta.com/v1).
The MCP server never touches databases directly: every tool call is one REST request with the caller's key
(shared metering, limits and plans). Endpoints are kept in the EP table: one place to edit when the contract changes.
ALPARTA MCP: thin wrapper over the REST API; every tool call = one REST request with the caller's key."""
import contextvars
import json
import os

import httpx
from urllib.parse import quote

API_BASE = os.environ.get("ALPARTA_API_BASE", "https://api.alparta.com/v1").rstrip("/")
VERSION = "0.2.0"

# key of the current request (HTTP mode: Authorization header; stdio: ALPARTA_API_KEY)
API_KEY = contextvars.ContextVar("alparta_api_key", default=None)

# --- ENDPOINT TABLE (keep in sync with the alparta-api CONTRACT.md) ---
EP = {
    "search_parts": ("GET", "/search"),
    "get_part": ("GET", "/parts/{brand}/{number}"),
    "get_crosses": ("GET", "/parts/{brand}/{number}/crosses"),
    "get_applicability": ("GET", "/parts/{brand}/{number}/applicability"),
    "search_vehicles": ("GET", "/vehicles/search"),
    "get_vehicle": ("GET", "/vehicles/{id}"),
    "get_vehicle_parts": ("GET", "/vehicles/{id}/parts"),
    "get_offers": ("GET", "/parts/{brand}/{number}/offers"),                 # currently 501 in the API (feature flag)
    "list_brands": ("GET", "/brands"),
    "list_vehicles": ("GET", "/vehicles"),
    "list_models": ("GET", "/vehicles/{make}/models"),
    "get_catalogs": ("GET", "/catalogs"),
    "decode_vin": ("GET", "/vin/{vin}"),
    "get_usage": ("GET", "/usage"),
}

ERRORS_RU = {
    401: "Неверный или отсутствующий ключ ALPARTA API. Получите ключ на https://app.alparta.com/cabinet и передайте как Bearer.",
    402: "Недостаточно баланса/квоты для платного запроса (VIN-расшифровка всегда платная). Пополните баланс: https://alparta.com/api",
    403: "Forbidden for this key or plan / Доступ запрещён для этого ключа или тарифа. MCP is available on the Pro plan and above / MCP доступен на тарифе Pro и выше (https://app.alparta.com/cabinet).",
    404: "Не найдено.",
    422: "Некорректные параметры запроса.",
    501: "Endpoint not enabled yet / Эндпоинт пока выключен.",
    429: "Превышен лимит запросов (дневная квота или частота). Повторите позже или смените тариф: https://alparta.com/api",
}


class ApiError(Exception):
    pass


def _clean(d):
    return {k: v for k, v in d.items() if v is not None and v != ""}


async def call(name, path_args=None, params=None):
    """One REST request. Returns a JSON object or raises ApiError with a readable message (RU + EN)."""
    method, tpl = EP[name]
    key = API_KEY.get() or os.environ.get("ALPARTA_API_KEY")
    if not key:
        raise ApiError("No API key / нет ключа. Pass Authorization: Bearer $API_KEY (HTTP) or set ALPARTA_API_KEY (stdio).")
    url = API_BASE + tpl.format(**{k: quote(str(v), safe="") for k, v in (path_args or {}).items()})
    try:
        async with httpx.AsyncClient(timeout=45) as cl:
            r = await cl.request(method, url, params=_clean(params or {}),
                          headers={"Authorization": "Bearer " + key, "User-Agent": "alparta-mcp/" + VERSION,
                                   "X-Alparta-Client": "mcp", "Accept": "application/json"})
    except httpx.HTTPError as e:
        raise ApiError("ALPARTA API unreachable / API недоступен: %s" % type(e).__name__)
    if r.status_code >= 400:
        detail = ""
        try:
            j = r.json()
            detail = j.get("error", {}).get("message") if isinstance(j.get("error"), dict) else (j.get("message") or j.get("error") or "")
        except Exception:
            pass
        ru = ERRORS_RU.get(r.status_code, "Ошибка API %d." % r.status_code)
        extra = ""
        if r.status_code == 429 and r.headers.get("retry-after"):
            extra = " Retry-After: %s s." % r.headers["retry-after"]
        raise ApiError("HTTP %d: %s%s%s" % (r.status_code, ru, extra, (" [API: %s]" % detail) if detail else ""))
    try:
        return r.json()
    except Exception:
        return {"raw": r.text[:4000]}

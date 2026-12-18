"""ALPARTA MCP server. HTTP (streamable, https://mcp.alparta.ru/mcp) and stdio (alparta-mcp)."""
import os
import sys
import time
import json

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

from . import core
from .core import ApiError, call

INSTRUCTIONS = (
    "ALPARTA: auto parts data (catalog, OEM/aftermarket crosses, applicability, brands, vehicles, VIN decoding). Source of all data: ALPARTA. "
    "Data comes from the ALPARTA Data API with your API key; each tool call costs 1 request unit of your plan (shared quota with REST; MCP is available on Pro and above). "
    "VIN decoding (decode_vin) is ALWAYS PAID and deducts balance; everything else uses the quota. "
    "Call get_usage to see remaining quota. Errors 402/429 mean no balance / rate limit.\n"
    "ALPARTA: данные по автозапчастям (каталог, кроссы, применимость, бренды, авто, расшифровка VIN). Источник данных: ALPARTA. "
    "Ключ ALPARTA API, квота общая с REST, вызов = 1 единица; MCP доступен на тарифе Pro и выше. decode_vin ВСЕГДА ПЛАТНЫЙ и списывает баланс; остальное имеет бесплатную дневную квоту. "
    "get_usage покажет остаток."
)

_args = os.environ.get("ALPARTA_MCP_HOSTS", "mcp.alparta.ru,mcp.alparta.ru:443,127.0.0.1:*,localhost:*").split(",")
mcp = FastMCP(
    "alparta", instructions=INSTRUCTIONS, host="127.0.0.1",
    port=int(os.environ.get("ALPARTA_MCP_PORT", "3520")), streamable_http_path="/mcp",
    stateless_http=True, json_response=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True, allowed_hosts=_args,
        allowed_origins=["https://mcp.alparta.ru", "https://alparta.ru", "http://127.0.0.1:*", "http://localhost:*"]))


def tool(fn):
    """API errors -> readable text in the tool result (isError) instead of crashing the server"""
    import functools

    @functools.wraps(fn)
    async def w(*a, **k):
        t0 = time.time()
        try:
            res = await fn(*a, **k)
            _log(fn.__name__, k, True, time.time() - t0)
            return res
        except ApiError as e:
            _log(fn.__name__, k, False, time.time() - t0, str(e)[:120])
            raise ValueError(str(e))
    return w


LOG = os.environ.get("ALPARTA_MCP_LOG", "/var/lib/alparta-mcp/access.log")


def _log(tool_name, args, ok, sec, err=None):
    if os.environ.get("ALPARTA_MCP_TRANSPORT", "http") != "http":
        return
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        a = {k: str(v)[:12] + "…" if tool_name == "decode_vin" else str(v)[:60] for k, v in args.items()}
        with open(LOG, "a", encoding="utf-8") as f:   # keys and full VINs are never logged
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tool": tool_name,
                                "args": a, "ok": ok, "sec": round(sec, 2), "err": err}, ensure_ascii=False) + "\n")
    except Exception:
        pass


@mcp.tool()
@tool
async def search_parts(query: str, brand: str | None = None, limit: int = 20) -> dict:
    """Search auto parts by article number (OEM or aftermarket). Returns matches with brand and number to use in get_part / get_crosses.
    Поиск запчастей по номеру/артикулу (OEM или аналог). Возвращает бренд и номер для get_part / get_crosses.
    Costs 1 request unit. query example: '04465-02220'."""
    return await call("search_parts", params={"q": query, "brand": brand, "limit": limit})


@mcp.tool()
@tool
async def get_part(brand: str, number: str) -> dict:
    """Part card: name, category, OE numbers, counters. brand and number as returned by search_parts.
    Карточка детали: название, категория, OE-номера. brand и number - из search_parts. 1 request unit."""
    return await call("get_part", {"brand": brand, "number": number})


@mcp.tool()
@tool
async def get_crosses(brand: str, number: str, kind: str = "all") -> dict:
    """Cross-references for a part: OEM numbers and interchangeable aftermarket analogs. kind: 'oe', 'iam' (aftermarket) or 'all'.
    Кроссы: оригинальные номера (oe), аналоги (iam) или всё (all). 1 request unit."""
    return await call("get_crosses", {"brand": brand, "number": number}, {"kind": kind})


if os.environ.get("ALPARTA_MCP_ENABLE_APPLICABILITY") == "1":   # on when features.applicability is true in the REST API
    @mcp.tool()
    @tool
    async def get_applicability(brand: str, number: str, make: str | None = None, model: str | None = None,
                                year: int | None = None, vin: str | None = None, limit: int = 100) -> dict:
        """Vehicles a part fits: make, model, generation, body, years, engine, fuel and a confidence score (0..1; 0.9+ means confirmed by several independent sources).
        Optional filters make/model/year; vin keeps only entries matching the decoded vehicle (VIN decoding is billed separately). 1 request unit."""
        return await call("get_applicability", {"brand": brand, "number": number},
                          {"make": make, "model": model, "year": year, "vin": vin, "limit": limit})

    @mcp.tool()
    @tool
    async def search_vehicles(make: str | None = None, model: str | None = None, year: int | None = None,
                              engine: str | None = None, type: str | None = None, limit: int = 50, offset: int = 0) -> dict:
        """Find vehicles in the ALPARTA vehicle database; returns ALPARTA vehicle ids for get_vehicle_parts. type: PC, CV, MC, ENG, AXLE (default PC). 1 request unit."""
        return await call("search_vehicles", params={"make": make, "model": model, "year": year, "engine": engine,
                                                     "type": type, "limit": limit, "offset": offset})

    @mcp.tool()
    @tool
    async def get_vehicle(vehicle_id: int) -> dict:
        """One vehicle by ALPARTA id (make, model, generation, body, years, engine, power, fuel). 1 request unit."""
        return await call("get_vehicle", {"id": vehicle_id})

    @mcp.tool()
    @tool
    async def get_vehicle_parts(vehicle_id: int, category: str | None = None, limit: int = 100, offset: int = 0, lang: str | None = None) -> dict:
        """Parts that fit a vehicle (brand, number, name, category, confidence). Optional category filter, paginated; lang: en or ru. 1 request unit."""
        return await call("get_vehicle_parts", {"id": vehicle_id}, {"category": category, "limit": limit, "offset": offset, "lang": lang})


if os.environ.get("ALPARTA_MCP_ENABLE_OFFERS") == "1":   # live supplier prices: not exposed in the first version
    @mcp.tool()
    @tool
    async def get_offers(brand: str, number: str) -> dict:
        """Live offers. Costs 3 request units."""
        return await call("get_offers", {"brand": brand, "number": number})


@mcp.tool()
@tool
async def list_brands(query: str | None = None, limit: int = 100, offset: int = 0) -> dict:
    """List part brands and brand families, filter by name substring (28,000+ brands).
    Список брендов запчастей и семейств с фильтром по названию. 1 request unit."""
    return await call("list_brands", params={"q": query, "limit": limit, "offset": offset})


@mcp.tool()
@tool
async def list_vehicles(type: str | None = None) -> dict:
    """List vehicle makes. type: PC (passenger), CV (commercial), MC (motorcycle), ENG (engine), AXLE.
    Список марок автомобилей; type: PC легковые, CV коммерческие, MC мото, ENG двигатели, AXLE оси. 1 request unit."""
    return await call("list_vehicles", params={"type": type})


@mcp.tool()
@tool
async def list_models(make: str) -> dict:
    """List models (names and years) of a vehicle make from list_vehicles.
    Модели марки (названия и годы). 1 request unit."""
    return await call("list_models", {"make": make})


@mcp.tool()
@tool
async def get_catalogs() -> dict:
    """Coverage of ALPARTA data by vehicle makes and markets. Покрытие данных ALPARTA по маркам и рынкам. 1 request unit."""
    return await call("get_catalogs")


@mcp.tool()
@tool
async def decode_vin(vin: str) -> dict:
    """Decode a 17-character VIN into make/model/year/confidence. PAID: ALWAYS charged outside the quota (VIN credit first, then account balance);
    HTTP 402 if neither is available. Call only when the user really needs VIN data.
    Расшифровка VIN (17 символов). ПЛАТНО: всегда вне квоты (сначала VIN-кредиты, потом баланс); без средств - ошибка 402."""
    v = vin.strip().upper()
    if len(v) != 17 or not v.isalnum() or any(c in v for c in "IOQ"):
        raise ValueError("VIN must be 17 chars A-Z0-9 without I, O, Q / VIN: 17 символов, без I, O, Q.")
    return await call("decode_vin", {"vin": v})


@mcp.tool()
@tool
async def get_usage() -> dict:
    """Current plan, remaining quota, balance, VIN credits and 30-day usage for this key. Free, not counted.
    Тариф, остаток квоты, баланс, VIN-кредиты и расход за 30 дней. Бесплатно."""
    return await call("get_usage")


@mcp.resource("alparta://about")
def about() -> str:
    """About ALPARTA MCP and billing / О сервисе и оплате"""
    return ("ALPARTA MCP: auto parts data for AI agents. Docs: https://alparta.ru/api/ · https://mcp.alparta.ru/docs\n"
            "Plans/keys: https://alparta.ru/api/ . decode_vin is always paid.\n"
            "ALPARTA MCP: данные по автозапчастям для ИИ-агентов. Тарифы и ключи: https://alparta.ru/api/")


@mcp.prompt()
def find_analogs(article: str) -> str:
    """Find analogs for a part number / Найти аналоги по артикулу"""
    return ("Use alparta search_parts for '%s', pick the best match (brand, number), then get_crosses, "
            "and summarise the analogs. Do not call decode_vin (paid). / "
            "Найди деталь по артикулу '%s' через search_parts, затем get_crosses; "
            "дай сводку аналогов. decode_vin не вызывай (платный)." % (article, article))


@mcp.prompt()
def check_part_info(brand: str, number: str) -> str:
    """Summarise a part: card, OE numbers, analogs / Сводка по детали"""
    return ("Use get_part and get_crosses for %s %s and summarise name, category, OE numbers and analogs. / "
            "Через get_part и get_crosses дай сводку по детали %s %s." % (brand, number, brand, number))


class Auth:
    """ASGI: the key is taken from Authorization: Bearer; a missing key means an immediate 401 (no API call).
    The REST API validates the key itself (shared metering); it is neither stored nor logged here."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        h = {k.decode().lower(): v.decode("latin-1") for k, v in scope["headers"]}
        a = h.get("authorization", "")
        tok = a[7:].strip() if a.lower().startswith("bearer ") else ""
        if scope["path"] == "/health":
            body = b'{"ok":true,"service":"alparta-mcp"}'
            await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"application/json")]})
            return await send({"type": "http.response.body", "body": body})
        if not tok:
            body = b'{"error":"unauthorized","hint":"Authorization: Bearer $API_KEY (get a key: https://alparta.ru/api/)"}'
            await send({"type": "http.response.start", "status": 401, "headers": [
                (b"content-type", b"application/json"), (b"www-authenticate", b"Bearer"), (b"cache-control", b"no-store")]})
            return await send({"type": "http.response.body", "body": body})
        t = core.API_KEY.set(tok)
        try:
            await self.app(scope, receive, send)
        finally:
            core.API_KEY.reset(t)


def main():
    if "--stdio" in sys.argv or os.environ.get("ALPARTA_MCP_TRANSPORT") == "stdio":
        os.environ["ALPARTA_MCP_TRANSPORT"] = "stdio"
        if not os.environ.get("ALPARTA_API_KEY"):
            print("ALPARTA_API_KEY is not set / не задан ALPARTA_API_KEY (https://alparta.ru/api/)", file=sys.stderr)
        mcp.run("stdio")
    else:
        import uvicorn
        uvicorn.run(Auth(mcp.streamable_http_app()), host="127.0.0.1", port=mcp.settings.port, log_level="warning",
                    proxy_headers=True, forwarded_allow_ips="127.0.0.1")


if __name__ == "__main__":
    main()

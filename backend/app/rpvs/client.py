import asyncio
import base64
import importlib
import os
from typing import Any, Awaitable, Callable
from urllib.parse import quote

httpx = importlib.import_module("httpx")

JsonDict = dict[str, Any]


class RpvsClient:
    def __init__(
        self,
        base_url: str | None = None,
        request_delay_ms: int | None = None,
        max_retries: int = 3,
        http_client: Any = None,
        sleep_func: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.base_url = (base_url or os.getenv("RPVS_BASE_URL") or "https://rpvs.gov.sk/opendatav2").rstrip("/")
        if request_delay_ms is None:
            request_delay_ms = int(os.getenv("RPVS_REQUEST_DELAY_MS", "200"))
        self.request_delay_ms = request_delay_ms
        self.max_retries = max_retries
        self._sleep = sleep_func
        self._client = http_client
        self._owns_client = http_client is None

    async def __aenter__(self) -> "RpvsClient":
        if self._client is None:
            self._client = httpx.AsyncClient(base_url=self.base_url, timeout=30.0)
            self._owns_client = True
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._client is not None and self._owns_client:
            await self._client.aclose()

    async def fetch_partner_ids(self, skip: int = 0, skiptoken: str | None = None) -> tuple[list[JsonDict], str | None]:
        # opendatav2 pages with $skiptoken (20 per page); $skip still works for the first page
        params = {"$skiptoken": skiptoken} if skiptoken else {"$skip": skip}
        payload = await self._request_json("GET", "Partneri", params=params)
        return payload.get("value", []), payload.get("@odata.nextLink")

    async def fetch_partner_detail(self, partner_id: int) -> JsonDict:
        expand = "KonecniUzivateliaVyhod,PartneriVerejnehoSektora,OpravneneOsoby,VerejniFunkcionari,Vymaz"
        return await self._request_json("GET", f"Partneri({partner_id})", params={"$expand": expand})

    async def fetch_pvs_entity_detail(self, pvs_id: int) -> JsonDict:
        expand = "PravnaForma,Adresa"
        return await self._request_json("GET", f"PartneriVerejnehoSektora({pvs_id})", params={"$expand": expand})

    async def fetch_document_ids(self, cislo_vlozky: int) -> list[JsonDict]:
        params = {
            "$filter": f"CisloVlozky eq {cislo_vlozky}",
            "$select": "Id,PlatnyOd,PlatnyDo,CisloVlozky",
        }
        try:
            payload = await self._request_json("GET", "VerifikacneDokumenty", params=params)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != 400:
                raise
            payload = await self._request_json(
                "GET",
                "VerifikacneDokumenty",
                params={"$filter": f"CisloVlozky eq {cislo_vlozky}"},
            )
        return payload.get("value", [])

    async def fetch_document_pdf(self, doc_id: int) -> bytes:
        payload = await self._request_json("GET", f"VerifikacneDokumenty({doc_id})")
        data = payload.get("Data", "")
        return base64.b64decode(data)

    async def _request_json(self, method: str, path: str, params: JsonDict | None = None) -> JsonDict:
        response = await self._request_with_retries(method=method, path=path, params=params)
        return response.json()

    async def _request_with_retries(
        self,
        method: str,
        path: str,
        params: JsonDict | None = None,
    ) -> Any:
        if self._client is None:
            self._client = httpx.AsyncClient(base_url=self.base_url, timeout=30.0)
            self._owns_client = True

        # Build URL with query string manually to avoid httpx URL-encoding $ characters
        url = path
        if params:
            query_parts = [f"{k}={quote(str(v), safe=',')}" for k, v in params.items()]
            url = f"{path}?{'&'.join(query_parts)}"

        backoff_seconds = [1, 2, 4]
        last_exc: Exception | None = None

        for attempt in range(self.max_retries + 1):
            try:
                if self.request_delay_ms > 0:
                    await self._sleep(self.request_delay_ms / 1000)
                response = await self._client.request(method, url)
                if response.status_code in {429, 503}:
                    if attempt < self.max_retries:
                        await self._sleep(backoff_seconds[min(attempt, len(backoff_seconds) - 1)])
                        continue
                response.raise_for_status()
                return response
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_exc = exc
                if attempt < self.max_retries:
                    await self._sleep(backoff_seconds[min(attempt, len(backoff_seconds) - 1)])
                    continue
                raise
            except httpx.HTTPStatusError as exc:
                last_exc = exc
                raise

        if last_exc is not None:
            raise last_exc
        raise RuntimeError("RPVS request failed")

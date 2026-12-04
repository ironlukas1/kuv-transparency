import base64
import importlib

pytest = importlib.import_module("pytest")

from app.rpvs.client import RpvsClient

httpx = importlib.import_module("httpx")


def _build_transport(handler):
    return httpx.MockTransport(handler)


@pytest.mark.asyncio
async def test_fetch_partner_ids_with_next_link():
    def handler(request):
        assert request.method == "GET"
        assert request.url.path.endswith("/Partneri")
        assert request.url.params.get("$skip") == "0"
        return httpx.Response(
            200,
            json={
                "value": [{"Id": 1, "CisloVlozky": 10}, {"Id": 2, "CisloVlozky": 20}],
                "@odata.nextLink": "https://rpvs.gov.sk/OpenData/Partneri?$skip=20",
            },
            request=request,
        )

    async with httpx.AsyncClient(base_url="https://rpvs.gov.sk/OpenData", transport=_build_transport(handler)) as http_client:
        client = RpvsClient(http_client=http_client, request_delay_ms=0)
        items, next_link = await client.fetch_partner_ids(skip=0)

    assert len(items) == 2
    assert items[0]["Id"] == 1
    assert next_link == "https://rpvs.gov.sk/OpenData/Partneri?$skip=20"


@pytest.mark.asyncio
async def test_fetch_partner_ids_without_next_link_terminates_pagination():
    def handler(request):
        return httpx.Response(200, json={"value": [{"Id": 1, "CisloVlozky": 10}]}, request=request)

    async with httpx.AsyncClient(base_url="https://rpvs.gov.sk/OpenData", transport=_build_transport(handler)) as http_client:
        client = RpvsClient(http_client=http_client, request_delay_ms=0)
        items, next_link = await client.fetch_partner_ids()

    assert items == [{"Id": 1, "CisloVlozky": 10}]
    assert next_link is None


@pytest.mark.asyncio
async def test_fetch_partner_detail_with_kuv_expand():
    def handler(request):
        assert request.url.path.endswith("/Partneri(100)")
        assert request.url.params.get("$expand") == (
            "KonecniUzivateliaVyhod,PartneriVerejnehoSektora,OpravneneOsoby,VerejniFunkcionari,Vymaz"
        )
        return httpx.Response(
            200,
            json={
                "Id": 100,
                "KonecniUzivateliaVyhod": [
                    {
                        "Id": 50,
                        "Meno": "Jan",
                        "Priezvisko": "Novak",
                        "DatumNarodenia": "1980-05-15",
                    }
                ],
            },
            request=request,
        )

    async with httpx.AsyncClient(base_url="https://rpvs.gov.sk/OpenData", transport=_build_transport(handler)) as http_client:
        client = RpvsClient(http_client=http_client, request_delay_ms=0)
        detail = await client.fetch_partner_detail(100)

    assert detail["Id"] == 100
    assert detail["KonecniUzivateliaVyhod"][0]["Priezvisko"] == "Novak"


@pytest.mark.asyncio
async def test_fetch_document_ids_requires_filter():
    def handler(request):
        assert request.url.path.endswith("/VerifikacneDokumenty")
        assert request.url.params.get("$filter") == "CisloVlozky eq 123"
        assert request.url.params.get("$select") == "Id,PlatnyOd,PlatnyDo,CisloVlozky"
        return httpx.Response(
            200,
            json={"value": [{"Id": 999, "CisloVlozky": 123, "PlatnyOd": "2024-01-01", "PlatnyDo": None}]},
            request=request,
        )

    async with httpx.AsyncClient(base_url="https://rpvs.gov.sk/OpenData", transport=_build_transport(handler)) as http_client:
        client = RpvsClient(http_client=http_client, request_delay_ms=0)
        docs = await client.fetch_document_ids(123)

    assert docs[0]["Id"] == 999


@pytest.mark.asyncio
async def test_fetch_document_pdf_decodes_base64_data():
    expected_pdf_bytes = b"%PDF-1.4\n...mock..."
    encoded = base64.b64encode(expected_pdf_bytes).decode("utf-8")

    def handler(request):
        assert request.url.path.endswith("/VerifikacneDokumenty(18014)")
        return httpx.Response(200, json={"Id": 18014, "Data": encoded}, request=request)

    async with httpx.AsyncClient(base_url="https://rpvs.gov.sk/OpenData", transport=_build_transport(handler)) as http_client:
        client = RpvsClient(http_client=http_client, request_delay_ms=0)
        content = await client.fetch_document_pdf(18014)

    assert content == expected_pdf_bytes


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [429, 503])
async def test_retry_with_exponential_backoff_on_429_and_503(status_code: int):
    attempts = 0
    sleep_calls: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleep_calls.append(seconds)

    def handler(request):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(status_code, json={"error": "transient"}, request=request)
        return httpx.Response(200, json={"value": [{"Id": 1, "CisloVlozky": 1}]}, request=request)

    async with httpx.AsyncClient(base_url="https://rpvs.gov.sk/OpenData", transport=_build_transport(handler)) as http_client:
        client = RpvsClient(http_client=http_client, request_delay_ms=0, sleep_func=fake_sleep)
        items, next_link = await client.fetch_partner_ids(skip=0)

    assert attempts == 2
    assert sleep_calls == [1]
    assert next_link is None
    assert items[0]["Id"] == 1


@pytest.mark.asyncio
async def test_pipeline_follows_skiptoken_pages():
    # opendatav2 pages with $skiptoken instead of $skip
    seen = []

    def handler(request):
        token = request.url.params.get("$skiptoken")
        seen.append(token)
        if token is None:
            return httpx.Response(200, json={"value": [{"Id": 1}], "@odata.nextLink": "https://x/Partneri?$skiptoken=Id-1"}, request=request)
        return httpx.Response(200, json={"value": [{"Id": 2}]}, request=request)

    from app.rpvs.pipeline import RpvsPipeline

    processed = []

    async def fake_process(client, stub, stats):
        processed.append(stub["Id"])

    async with httpx.AsyncClient(base_url="https://rpvs.gov.sk/opendatav2", transport=_build_transport(handler)) as http_client:
        pipeline = RpvsPipeline(client=RpvsClient(http_client=http_client, request_delay_ms=0))
        pipeline._process_partner = fake_process
        await pipeline.run(count=5)

    assert seen == [None, "Id-1"]
    assert processed == [1, 2]

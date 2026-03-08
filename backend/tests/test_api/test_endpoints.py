import importlib

pytest = importlib.import_module("pytest")
pytest_asyncio = importlib.import_module("pytest_asyncio")

from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest_asyncio.fixture
async def api_client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client


@pytest.mark.asyncio
async def test_health_returns_ok(api_client: AsyncClient):
    response = await api_client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"


@pytest.mark.asyncio
async def test_health_has_counts(api_client: AsyncClient):
    response = await api_client.get("/health")
    payload = response.json()
    assert isinstance(payload.get("companies_count"), int)
    assert isinstance(payload.get("kuv_count"), int)
    assert isinstance(payload.get("red_flags_count"), int)
    assert payload.get("version") == "1.0.0"


@pytest.mark.asyncio
async def test_companies_list_paginated(api_client: AsyncClient):
    response = await api_client.get("/api/v1/companies", params={"page": 1, "page_size": 5})
    assert response.status_code == 200
    payload = response.json()
    assert "items" in payload
    assert payload["page"] == 1
    assert payload["page_size"] == 5
    assert isinstance(payload["total"], int)


@pytest.mark.asyncio
async def test_companies_list_search_filter(api_client: AsyncClient):
    baseline = await api_client.get("/api/v1/companies", params={"page": 1, "page_size": 1})
    assert baseline.status_code == 200
    items = baseline.json()["items"]
    if not items:
        pytest.skip("No companies in seeded DB")
    ico = items[0]["ico"]

    filtered = await api_client.get("/api/v1/companies", params={"search": ico})
    assert filtered.status_code == 200
    filtered_items = filtered.json()["items"]
    assert any(company["ico"] == ico for company in filtered_items)


@pytest.mark.asyncio
async def test_companies_list_kuv_type_filter(api_client: AsyncClient):
    response = await api_client.get(
        "/api/v1/companies", params={"kuv_type": "management_substitute", "page_size": 50}
    )
    assert response.status_code == 200
    payload = response.json()
    for company in payload["items"]:
        assert any(entry["kuv_type"] == "management_substitute" for entry in company["kuv_entries"])


@pytest.mark.asyncio
async def test_company_detail_not_found_404(api_client: AsyncClient):
    response = await api_client.get("/api/v1/companies/999999999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_company_detail_returns_kuv_entries(api_client: AsyncClient):
    baseline = await api_client.get("/api/v1/companies", params={"page": 1, "page_size": 1})
    assert baseline.status_code == 200
    items = baseline.json()["items"]
    if not items:
        pytest.skip("No companies in seeded DB")

    company_id = items[0]["id"]
    response = await api_client.get(f"/api/v1/companies/{company_id}")
    assert response.status_code == 200
    payload = response.json()
    assert "kuv_entries" in payload
    assert "documents" in payload
    assert "red_flags" in payload


@pytest.mark.asyncio
async def test_person_detail(api_client: AsyncClient):
    companies = await api_client.get("/api/v1/companies", params={"page": 1, "page_size": 50})
    assert companies.status_code == 200
    person_id = None
    for company in companies.json()["items"]:
        for entry in company["kuv_entries"]:
            person = entry.get("person")
            if person:
                person_id = person["id"]
                break
        if person_id:
            break

    if not person_id:
        pytest.skip("No person found via KUV entries")

    response = await api_client.get(f"/api/v1/persons/{person_id}")
    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == person_id
    assert "companies" in payload


@pytest.mark.asyncio
async def test_red_flags_paginated(api_client: AsyncClient):
    response = await api_client.get("/api/v1/red-flags", params={"page": 1, "page_size": 10})
    assert response.status_code == 200
    payload = response.json()
    assert "items" in payload
    assert payload["page"] == 1
    assert payload["page_size"] == 10
    assert isinstance(payload["total"], int)


@pytest.mark.asyncio
async def test_graph_returns_nodes_and_edges(api_client: AsyncClient):
    baseline = await api_client.get("/api/v1/companies", params={"page": 1, "page_size": 1})
    assert baseline.status_code == 200
    items = baseline.json()["items"]
    if not items:
        pytest.skip("No companies in seeded DB")

    company_id = items[0]["id"]
    response = await api_client.get(f"/api/v1/graph/{company_id}")
    assert response.status_code == 200
    payload = response.json()
    assert "nodes" in payload
    assert "edges" in payload
    assert all("data" in node for node in payload["nodes"])
    assert all("data" in edge for edge in payload["edges"])


@pytest.mark.asyncio
async def test_stats_returns_counts(api_client: AsyncClient):
    response = await api_client.get("/api/v1/stats")
    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload["total_companies"], int)
    assert isinstance(payload["management_substitute_count"], int)
    assert isinstance(payload["real_owner_count"], int)
    assert isinstance(payload["unknown_count"], int)
    assert isinstance(payload["total_red_flags"], int)
    assert isinstance(payload["red_flags_by_type"], dict)


@pytest.mark.asyncio
async def test_cors_headers_present(api_client: AsyncClient):
    response = await api_client.get("/health", headers={"Origin": "http://example.com"})
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "*"

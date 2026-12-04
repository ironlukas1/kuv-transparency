# KÚV Transparency Tool

![hackathon](https://img.shields.io/badge/OpenData%20Heroes-2025-6b3fe0)
![for](https://img.shields.io/badge/for-Transparency%20International%20Slovensko-0a7)
![stack](https://img.shields.io/badge/FastAPI%20·%20PostgreSQL%20·%20React-informational)

**Finds companies whose "beneficial owner" in the Slovak public register is really just
their management.** Built at the OpenData Heroes 2025 hackathon for Transparency
International Slovensko, on the live data of the RPVS register.

![dashboard: 401 companies, 112 management-substitute entries, 101 red flags](docs/dashboard.jpg)

## The problem

Companies that do business with the Slovak state must name their beneficial owners
(KÚV, *konečný užívateľ výhod*) in the public register RPVS. But §6a ods. 2 of the AML
act allows an exception: when no real owner can be identified, the company may list its
**senior management** instead. In the register data both cases look identical, so
journalists and TI-SK's portals can't tell a real owner from a stand-in.

The difference is only written in the **verification documents**, PDFs attached to each
entry. This tool reads them.

## What it does

1. **Imports** companies, beneficial owners and verification documents from the RPVS
   OData API (async, retries, rate-limit aware, person deduplication).
2. **Reads every verification PDF** (PyMuPDF) and detects §6a ods. 2 wording with
   Slovak legal-language patterns, with a confidence score.
3. **Raises red flags**: §6a exemption used, beneficial owners changed 3+ times in 2
   years, one person as owner of many companies.
4. **Shows it**: searchable company register, company detail with flags and documents,
   and an interactive ownership graph. Slovak and English UI.

On a sample of **401 companies** from the live register it found **26 verification
documents** invoking §6a ods. 2, covering **112 listed "owners"** who are really
management, plus 75 companies with frequent ownership changes.

| company detail | ownership graph |
|---|---|
| ![company detail with §6a badges and red flags](docs/company.jpg) | ![ownership graph](docs/graph.jpg) |

<sub>People's names are shortened to initials in these screenshots; the app shows the
register data as published.</sub>

## Architecture

```mermaid
graph LR
    A[RPVS OData API] -->|httpx| B[Import pipeline]
    B --> C[(PostgreSQL)]
    B -->|PDFs| F[PDF parser]
    F -->|regex| G[§6a detector]
    G --> C
    C --> H[Red flag engine]
    H --> C
    C -->|SQLAlchemy| D[FastAPI]
    D --> E[React dashboard]
```

Details: [docs/pipeline.md](docs/pipeline.md) (the five automated parts) and
[docs/modules.md](docs/modules.md) (reusable modules).

## Run it

```bash
docker compose up -d --build     # database, API (migrates itself), web UI
make seed                        # import 500 companies from the live register (~7 min)
```

Open http://localhost:3000. API docs: http://localhost:8000/docs.

## Tests

```bash
docker compose exec db psql -U postgres -c "create database odh_test"   # once
make test                                            # backend, 55 tests
docker compose exec backend pytest -m integration    # also hits the live RPVS API
cd frontend && npm ci && npx vitest run              # frontend
```

CI runs the backend and frontend suites on every push.

## After the hackathon

In December 2026 I brought it back to life: RPVS had moved its API to `/opendatav2` with
a different paging scheme, so the importer stopped after 20 companies. Now it follows the
new API, migrates its database on start, serves the API through the web server (no more
hard-coded `localhost:8000`), and the test suite is green again.

## Stack

Python 3.12 · FastAPI · SQLAlchemy (async) · Alembic · PostgreSQL 16 · PyMuPDF ·
React 18 · TypeScript · Tailwind CSS · Cytoscape.js · Docker Compose

## License

MIT, see [LICENSE](LICENSE).

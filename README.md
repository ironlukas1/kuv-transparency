# KÚV Transparency Tool

**OpenData Heroes Hackathon 2025 | Transparency International Slovensko**

## Problem

Slovak law requires companies to disclose their beneficial owners (known as "konečný užívateľ výhod" or KÚV) in the public RPVS register. However, §6a ods. 2 of the beneficial ownership legislation contains a problematic exemption: when a company cannot identify its beneficial owners through normal ownership structures, it is permitted to list "management" (the company's executive leadership) as the beneficial owner instead of real individuals.

This exemption creates a transparency loophole. While it was intended for edge cases with complex ownership chains, some companies may exploit it to obscure their true beneficial ownership. By listing generic "management" roles instead of specific individuals with ownership stakes, these companies make it difficult for journalists, investigators, and the public to understand who actually controls and benefits from the company. This tool automatically identifies documents using the §6a ods. 2 exemption and flags them for further review, helping to close this transparency gap.

## Architecture

```mermaid
graph LR
    A[RPVS OData API] -->|httpx| B[Data Pipeline]
    B -->|asyncpg| C[(PostgreSQL)]
    C -->|SQLAlchemy| D[FastAPI REST API]
    D -->|fetch| E[React Dashboard]
    B -->|PyMuPDF| F[PDF Parser]
    F -->|regex| G[§6a Detector]
    G --> C
    C -->|SQL| H[Red Flag Engine]
    H --> C
```

## Quickstart

```bash
cp .env.example .env
docker compose up -d
# Wait for services to be healthy (~30s)
docker compose exec backend alembic upgrade head
make seed
# Open http://localhost:3000
```

## API Documentation

Interactive API documentation available at: http://localhost:8000/docs

## Project Structure

```
odh/
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI endpoints
│   │   ├── models/           # SQLAlchemy models
│   │   ├── rpvs/             # RPVS data fetcher
│   │   ├── parser/           # PDF parser and KÚV detector
│   │   ├── flags/            # Red flag detection engine
│   │   ├── finstat/          # FinStat API integration (stub)
│   │   ├── database.py       # Database configuration
│   │   └── seed.py           # Data seeding CLI
│   ├── alembic/              # Database migrations
│   ├── tests/                # Test suite
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── pages/            # Page components
│   │   ├── types/            # TypeScript types
│   │   └── i18n/             # Internationalization
│   └── Dockerfile
├── docker-compose.yml
├── Makefile
├── agents.md                 # Automated components documentation
├── skills.md                 # Reusable modules documentation
└── README.md
```

## Demo Instructions

Step-by-step walkthrough for hackathon judges:

1. **Open the dashboard** at http://localhost:3000 - You'll see a table of companies with statistics cards showing total companies, red flags, and parsed documents.

2. **Click on any company** - This opens the detail page showing:
   - Company metadata (name, ICO, legal form, address)
   - KÚV entries (beneficial ownership records with person details and validity dates)
   - Red flags (suspicious patterns detected by the system)
   - Verification documents (PDFs fetched from RPVS with parsing status)

3. **Click the "Graph" button** - This displays an interactive ownership network visualization:
   - Blue rectangles represent companies
   - Green ellipses represent people
   - Edges show beneficial ownership relationships
   - Badges on edges indicate the KÚV type (management_substitute, direct_owner, etc.)
   - Pan, zoom, and click nodes to explore the network

4. **Switch languages** - Use the 🇸🇰/🇬🇧 toggle in the top navigation to switch between Slovak and English interfaces.

5. **Explore the API** at http://localhost:8000/docs - Interactive Swagger UI documenting all REST endpoints with live testing capabilities.

## Tech Stack

- Python 3.12
- FastAPI
- SQLAlchemy (async)
- PostgreSQL 16
- React 18
- TypeScript
- Tailwind CSS
- Cytoscape.js
- PyMuPDF
- Docker Compose

## License

MIT

# KÚV Transparency Tool — Automated Components

This document describes the 5 automated components that comprise the KÚV Transparency Tool pipeline.

## RPVS Data Fetcher

**Role:** Fetches company and KÚV data from RPVS OData API.

**Inputs:** RPVS OData API (https://rpvs.gov.sk/opendatav2/)

**Outputs:** Companies, persons, kuv_entries, and documents in PostgreSQL

**How it works:** Uses httpx async client to fetch data from the RPVS OData v2 API with pagination via $skip/$top parameters. Implements retry logic for handling 429 (rate limit) and 503 (service unavailable) responses. Person deduplication is handled via NFC-normalized dedup_key that combines first name, last name, and date of birth. The fetcher stores company metadata, verification documents, and beneficial ownership relationships.

## PDF Parser

**Role:** Extracts text from RPVS verification documents.

**Inputs:** PDF bytes (base64-decoded from API)

**Outputs:** KuvDetectionResult containing kuv_type, confidence_score, and matched_patterns

**How it works:** Uses PyMuPDF (fitz) library to extract raw text from verification documents. Text is NFC-normalized for consistent Unicode representation. The parser then applies 5 Slovak regex patterns that match language from §6a ods. 2 of the beneficial ownership legislation, identifying documents where companies list "management" as the beneficial owner rather than real individuals.

## Red Flag Engine

**Role:** Detects suspicious patterns across KÚV data.

**Inputs:** Parsed documents, company data, and KÚV data in PostgreSQL

**Outputs:** red_flags table rows containing flag_type, severity, and description

**How it works:** Runs 3 SQL-based detectors that identify concerning patterns:
- **Section6aDetector (HIGH severity):** Identifies companies using §6a ods. 2 management substitution instead of naming real beneficial owners
- **KuvManyCompaniesDetector (MEDIUM severity):** Flags individuals listed as beneficial owners across many companies, suggesting potential nominee arrangements
- **FrequentKuvChangesDetector (LOW severity):** Detects companies with frequent beneficial ownership changes, which may indicate ownership obfuscation

## REST API Server

**Role:** Serves enriched KÚV data to frontend.

**Inputs:** HTTP requests

**Outputs:** JSON responses

**How it works:** FastAPI server with async SQLAlchemy ORM queries against PostgreSQL. Provides endpoints for company listings, detail views, person profiles, red flag queries, ownership network graphs, and aggregate statistics. Key endpoints include:
- `/health` - Service health check
- `/api/v1/companies` - Paginated company list with filters
- `/api/v1/companies/{id}` - Company detail with KÚV entries and red flags
- `/api/v1/persons/{id}` - Person profile with all company relationships
- `/api/v1/red-flags` - Filterable red flag listings
- `/api/v1/graph/{id}` - Ownership network graph data
- `/api/v1/stats` - Aggregate statistics dashboard

## Frontend Dashboard

**Role:** Interactive bilingual dashboard for exploring KÚV data.

**Inputs:** REST API responses

**Outputs:** Rendered UI

**How it works:** React 18 application with TypeScript, Tailwind CSS styling, and Cytoscape.js for network visualizations. Uses fCoSE (force-directed compound spring embedder) layout algorithm for ownership graphs. Supports bilingual operation (Slovak/English) with language toggle. Key features include:
- Company table with sorting and filtering
- Detail pages showing KÚV entries, verification documents, and red flags
- Interactive ownership network graphs with nodes for companies (blue rectangles) and persons (green ellipses)
- Edges labeled with KÚV type badges
- Statistics dashboard with aggregate metrics

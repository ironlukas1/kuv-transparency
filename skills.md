# KÚV Transparency Tool — Reusable Modules

This document describes the 6 reusable modules that can be leveraged across the KÚV Transparency Tool.

## rpvs.client.RpvsClient

Async OData v2 client for communicating with the RPVS API.

**Methods:**
- `list_partners(skip, top)` - Fetch paginated list of RPVS partners
- `get_partner(id, expand)` - Fetch detailed partner information with optional expansions
- `list_verification_docs(cislo_vlozky)` - Fetch verification documents for a company
- `fetch_document_pdf(doc_id)` - Download PDF bytes for a verification document

**Features:**
- Retry logic with exponential backoff for handling transient failures (429, 503)
- Manual URL encoding to work around httpx bug that double-encodes $ characters in OData query parameters
- Async context manager support for proper resource cleanup
- Configurable timeouts and rate limiting

## parser.pdf_parser.extract_text_from_pdf

Standalone function for extracting text content from PDF documents.

**Signature:** `extract_text_from_pdf(pdf_bytes: bytes) -> str`

**Implementation:** Uses PyMuPDF (fitz) library to extract raw text from all pages. Output is NFC-normalized to ensure consistent Unicode representation across different PDF encoders.

**Error handling:** Raises `PdfTextExtractionError` on failure (corrupted PDFs, unsupported formats, etc.)

**Use cases:** Extracting text from verification documents, processing uploaded PDFs, analyzing document content

## parser.kuv_detector.KuvDetector

Stateless detector for identifying beneficial ownership patterns in document text.

**Method:** `detect(text: str) -> KuvDetectionResult`

**Implementation:** Applies 5 regex patterns targeting Slovak legal language from §6a ods. 2 legislation. Patterns match phrases indicating management substitution instead of real beneficial owner disclosure.

**Output:** Returns `KuvDetectionResult` containing:
- `kuv_type` - Enum: `management_substitute`, `direct_owner`, or `unknown`
- `confidence_score` - Float 0.0-1.0 indicating match strength
- `matched_patterns` - List of pattern identifiers that triggered

**Design:** Stateless design allows easy testing and reuse across different contexts (batch processing, real-time analysis, CLI tools)

## models.person.generate_dedup_key

Utility function for generating deduplicated person identifiers.

**Signature:** `generate_dedup_key(first_name: str, last_name: str, dob: date | None) -> str`

**Implementation:** 
1. NFC-normalizes input strings for consistent Unicode representation
2. Converts to lowercase
3. Strips whitespace
4. Formats as: `"first last YYYY-MM-DD"`

**Important:** Ignores `title_prefix` and `title_suffix` fields, as these are not reliable identifiers (titles can change, be formatted differently, etc.)

**Use cases:** Person deduplication during data import, matching person records across systems, preventing duplicate person entries

## flags.engine.FlagEngine

Orchestrator for detecting suspicious patterns across KÚV data.

**Method:** `run(session: AsyncSession) -> dict`

**Implementation:**
1. **Pre-processing phase:** Fetches unparsed documents from database, downloads PDFs, runs KuvDetector, updates document records with detection results
2. **Detection phase:** Runs 3 detectors in sequence:
   - Section6aDetector - HIGH severity flags for §6a management substitution
   - KuvManyCompaniesDetector - MEDIUM severity flags for individuals appearing across many companies
   - FrequentKuvChangesDetector - LOW severity flags for companies with frequent ownership changes

**Returns:** Summary dictionary with counts per detector:
```python
{
    "parsed_documents": 123,
    "Section6aDetector": 45,
    "KuvManyCompaniesDetector": 12,
    "FrequentKuvChangesDetector": 8
}
```

**Design:** Modular detector architecture allows easy addition of new detection rules

## Frontend GraphView

React component for rendering interactive ownership network visualizations.

**Props:**
- `companyId: number` - ID of company to visualize

**Implementation:**
1. Fetches graph data from `/api/v1/graph/{id}` endpoint
2. Transforms API response into Cytoscape.js format
3. Applies fCoSE (force-directed compound spring embedder) layout
4. Renders with styled nodes and edges:
   - Company nodes: Blue rectangles with company name labels
   - Person nodes: Green ellipses with person name labels
   - Edges: Directed arrows with KÚV type badges (management_substitute, direct_owner, etc.)

**Features:**
- Interactive pan and zoom
- Node selection and highlighting
- Responsive sizing
- Loading states and error handling

**Use cases:** Visualizing ownership networks, exploring beneficial ownership chains, identifying complex ownership structures

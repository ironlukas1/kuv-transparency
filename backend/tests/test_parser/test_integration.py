from pathlib import Path
import importlib

pytest = importlib.import_module("pytest")
KuvType = importlib.import_module("app.models.kuv_entry").KuvType
KuvDetector = importlib.import_module("app.parser.kuv_detector").KuvDetector
extract_text_from_pdf = importlib.import_module("app.parser.pdf_parser").extract_text_from_pdf
RpvsClient = importlib.import_module("app.rpvs.client").RpvsClient


def _fixture_path(doc_id: int) -> Path:
    return Path(__file__).resolve().parent.parent / "fixtures" / f"rpvs_doc_{doc_id}.pdf"


async def _resolve_document_ids(limit: int = 3) -> list[int]:
    ids: list[int] = []
    async with RpvsClient() as client:
        for cislo_vlozky in [1, 2, 3, 4, 5]:
            docs = await client.fetch_document_ids(cislo_vlozky)
            for doc in docs:
                doc_id = doc.get("Id")
                if isinstance(doc_id, int) and doc_id not in ids:
                    ids.append(doc_id)
                if len(ids) >= limit:
                    return ids
    return ids


async def _get_or_cache_pdf(doc_id: int) -> bytes:
    path = _fixture_path(doc_id)
    if path.exists():
        return path.read_bytes()

    async with RpvsClient() as client:
        pdf_bytes = await client.fetch_document_pdf(doc_id)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pdf_bytes)
    return pdf_bytes


@pytest.mark.integration
@pytest.mark.asyncio
async def test_integration_extract_and_detect_on_real_rpvs_pdfs():
    detector = KuvDetector()
    doc_ids = await _resolve_document_ids(limit=3)

    assert len(doc_ids) >= 1

    valid_types = {
        KuvType.MANAGEMENT_SUBSTITUTE.value,
        KuvType.REAL_OWNER.value,
        KuvType.UNKNOWN.value,
    }
    valid_confidences = {0.5, 0.6, 0.9}

    for doc_id in doc_ids:
        pdf_bytes = await _get_or_cache_pdf(doc_id)
        text = extract_text_from_pdf(pdf_bytes)
        result = detector.detect(text)

        assert result.kuv_type in valid_types
        assert result.confidence_score in valid_confidences
        assert isinstance(result.matched_patterns, list)

import importlib
import unicodedata

fitz = importlib.import_module("fitz")
pytest = importlib.import_module("pytest")
KuvType = importlib.import_module("app.models.kuv_entry").KuvType
PdfTextExtractionError = importlib.import_module("app.parser").PdfTextExtractionError
KuvDetector = importlib.import_module("app.parser.kuv_detector").KuvDetector
extract_text_from_pdf = importlib.import_module("app.parser.pdf_parser").extract_text_from_pdf
extract_company_info_from_pdf = importlib.import_module("app.parser.pdf_parser").extract_company_info_from_pdf


def create_test_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text, fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_extract_text_returns_string():
    text = "Toto je testovaci text pre PDF parser. Obsah je dostatocne dlhy na spracovanie."
    pdf_bytes = create_test_pdf(text)

    result = extract_text_from_pdf(pdf_bytes)

    assert isinstance(result, str)
    assert result.strip()


def test_extract_text_nfc_normalized():
    decomposed = unicodedata.normalize("NFD", "štatutárny orgán má dostatok znakov pre validny test parsera")
    pdf_bytes = create_test_pdf(decomposed)

    result = extract_text_from_pdf(pdf_bytes)

    assert result == unicodedata.normalize("NFC", result)


def test_extract_text_short_text_raises():
    pdf_bytes = create_test_pdf("kratky text")

    with pytest.raises(PdfTextExtractionError):
        extract_text_from_pdf(pdf_bytes)


def test_extract_text_invalid_bytes_raises():
    with pytest.raises(Exception):
        extract_text_from_pdf(b"not-a-pdf")


def test_detector_two_patterns_management_substitute():
    detector = KuvDetector()
    text = "Podla § 6a ods. 2 nebolo možné určiť skutocneho vlastnika vyhod."

    result = detector.detect(text)

    assert result.kuv_type == KuvType.MANAGEMENT_SUBSTITUTE.value
    assert result.confidence_score == 0.9
    assert len(result.matched_patterns) >= 2


def test_detector_one_pattern_management_substitute():
    detector = KuvDetector()
    text = "Vyhlasenie obsahuje iba vetu: nebolo možné určiť konecneho uzivatela vyhod."

    result = detector.detect(text)

    assert result.kuv_type == KuvType.MANAGEMENT_SUBSTITUTE.value
    assert result.confidence_score == 0.6
    assert len(result.matched_patterns) == 1


def test_detector_zero_patterns_unknown():
    detector = KuvDetector()
    text = "Bezny text bez relevantnych pravnych formulacii a bez klucovych slov."

    result = detector.detect(text)

    assert result.kuv_type == KuvType.UNKNOWN.value
    assert result.confidence_score == 0.5
    assert result.matched_patterns == []


def test_detector_diacritics_handling():
    detector = KuvDetector()
    text = "štatutárny orgán zastupuje spolocnost a vrcholový manažment vykonava riadenie."

    result = detector.detect(text)

    assert "pattern_statutarny" in result.matched_patterns
    assert "pattern_vrcholovy" in result.matched_patterns
    assert result.confidence_score == 0.9


def test_detector_snippet_extraction():
    detector = KuvDetector()
    prefix = "X" * 320
    match_text = " Podla § 6a ods. 2 je uvedena zakonita konstrukcia. "
    suffix = "Y" * 320
    text = prefix + match_text + suffix

    result = detector.detect(text)

    assert result.matched_patterns
    assert "§ 6a ods. 2" in result.raw_text_snippet
    assert len(result.raw_text_snippet) <= 500


def test_detector_nfc_normalization():
    detector = KuvDetector()
    text = unicodedata.normalize(
        "NFD",
        "štatutárny orgán a vrcholový manažment boli uvedeni v dokumente.",
    )

    result = detector.detect(text)

    assert "pattern_statutarny" in result.matched_patterns
    assert "pattern_vrcholovy" in result.matched_patterns


def test_extract_company_info_format_a_prefers_partner_section_not_law_firm():
    text = (
        "Oprávnená osoba:\n"
        "Obchodné meno:\n"
        "KELLER & Partners, s. r. o.\n"
        "Sídlo:\n"
        "Kuzmányho 3, 921 01 Piešťany\n"
        "IČO:\n"
        "47 235 217\n\n"
        "Partner verejného sektora:\n"
        "Obchodné meno:\n"
        "PROVA Slovakia, spol. s r.o.\n"
        "Sídlo:\n"
        "Mikovíniho 11, 917 01 Trnava\n"
        "IČO:\n"
        "31 438 806\n"
    )

    info = extract_company_info_from_pdf(text)

    assert info["name"] == "PROVA Slovakia, spol. s r.o"
    assert info["address"] == "Mikovíniho 11, 917 01 Trnava"
    assert info["ico"] == "31438806"


def test_extract_company_info_format_b_handles_identifikacne_cislo_organizacie():
    text = (
        "Oprávnená osoba v zmysle § 2 ods. 1 písm. b) Zákona\n"
        "Obchodné meno\n"
        "KUTAN & PARTNERS s. r. o.\n"
        "Sídlo\n"
        "Rajská 15/A, 811 08 Bratislava\n\n"
        "Partner verejného sektora v zmysle § 2 ods. 1 písm. a) Zákona\n"
        "Obchodné meno\n"
        "De minimis, spol. s r. o.\n"
        "Sídlo\n"
        "Lovinského 22, 811 04 Bratislava\n"
        "Identifikačné číslo organizácie\n"
        "36 868 949\n"
    )

    info = extract_company_info_from_pdf(text)

    assert info["name"] == "De minimis, spol. s r. o"
    assert info["address"] == "Lovinského 22, 811 04 Bratislava"
    assert info["ico"] == "36868949"


def test_extract_company_info_format_c_inline_paragraph_extracts_name_address_ico():
    text = (
        "Partner verejného sektora:\n"
        "DARTIN SLOVENSKO, spol. s r.o., so sídlom: Ľ. Podjavorinskej 25, 080 05 Prešov,\n"
        "IČO: 31 676 936, zapísaná v obchodnom registri..."
    )

    info = extract_company_info_from_pdf(text)

    assert info["name"] == "DARTIN SLOVENSKO, spol. s r.o"
    assert info["address"] == "Ľ. Podjavorinskej 25, 080 05 Prešov"
    assert info["ico"] == "31676936"


def test_extract_company_info_fallback_whole_text_when_partner_section_missing():
    text = (
        "Obchodné meno: Testovacia firma s.r.o.\n"
        "IČO: 1234567\n"
        "Typ subjektu: spoločnosť s ručením obmedzeným\n"
        "Sídlo:\n"
        "Hlavná 1, 811 01 Bratislava"
    )

    info = extract_company_info_from_pdf(text)

    assert info["name"] == "Testovacia firma s.r.o"
    assert info["ico"] == "01234567"
    assert info["legal_form"] == "spoločnosť s ručením obmedzeným"
    assert info["address"] == "Hlavná 1, 811 01 Bratislava"


def test_extract_company_info_returns_none_for_missing_values():
    info = extract_company_info_from_pdf("Bez relevantných údajov")

    assert info == {"name": None, "ico": None, "legal_form": None, "address": None}

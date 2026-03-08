import unicodedata
import importlib
import re

from . import PdfTextExtractionError


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    fitz = importlib.import_module("fitz")
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    texts: list[str] = []

    try:
        for page in doc:
            for block in page.get_text("blocks"):
                block_text = block[4]
                if block_text:
                    texts.append(block_text)
    finally:
        doc.close()

    text = "\n".join(texts)
    normalized_text = unicodedata.normalize("NFC", text)

    if len(normalized_text.strip()) < 50:
        raise PdfTextExtractionError("PDF appears to be scanned or has no text layer")

    return normalized_text


def _normalize_for_match(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value)
    without_diacritics = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", without_diacritics).strip().lower()


def _extract_partner_section(text: str) -> str | None:
    marker_match = re.search(
        r"(?is)\bPartner\s+verejn(?:é|e)ho\s+sektora(?:\s+v\s+zmysle[^\n]*)?\s*:?",
        text,
    )
    if not marker_match:
        return None

    section_text = text[marker_match.end() :]
    boundary_pattern = (
        r"(?mi)^\s*(?:Overenie|Identifikácia|Identifikacia|Konečný\s+užívateľ|"
        r"Konecny\s+uzivatel|Oprávnená\s+osoba|Opravnena\s+osoba)\s*:?\s*$"
        r"|^\s*(?:I{1,3}|IV|V)\.\s*"
    )
    boundary_match = re.search(
        boundary_pattern,
        section_text,
    )
    if boundary_match:
        section_text = section_text[: boundary_match.start()]

    cleaned = section_text.strip()
    return cleaned or None


def _extract_labeled_value(text: str, labels: list[str], multiline: bool = False) -> str | None:
    normalized_labels = {_normalize_for_match(label) for label in labels}
    raw_lines = text.splitlines()
    labels_for_stop = {
        _normalize_for_match(label)
        for label in [
            "Obchodné meno",
            "Obchodne meno",
            "Názov",
            "Nazov",
            "Sídlo",
            "Sidlo",
            "IČO",
            "ICO",
            "Identifikačné číslo",
            "Identifikacne cislo",
            "Identifikačné číslo organizácie",
            "Identifikacne cislo organizacie",
            "Právna forma",
            "Pravna forma",
            "Partner verejného sektora",
            "Partner verejneho sektora",
            "Oprávnená osoba",
            "Opravnena osoba",
        ]
    }

    for idx, raw_line in enumerate(raw_lines):
        stripped = raw_line.strip()
        if not stripped:
            continue

        normalized_line = _normalize_for_match(stripped)
        is_target_label = False
        inline_value = ""
        for label in normalized_labels:
            if normalized_line == label or normalized_line.startswith(f"{label}:"):
                is_target_label = True
                if ":" in stripped:
                    inline_value = stripped.split(":", 1)[1].strip()
                break

        if not is_target_label:
            continue

        if inline_value:
            return inline_value.rstrip(",.")

        collected: list[str] = []
        for next_line in raw_lines[idx + 1 :]:
            candidate = next_line.strip()
            if not candidate:
                break

            normalized_candidate = _normalize_for_match(candidate)
            if any(normalized_candidate == stop_label or normalized_candidate.startswith(f"{stop_label}:") for stop_label in labels_for_stop):
                break

            collected.append(candidate)
            if not multiline:
                break

        if collected:
            value = " ".join(collected).strip()
            return value.rstrip(",.")

    return None


def _extract_ico(text: str) -> str | None:
    ico_match = re.search(
        r"(?:IČO|ICO|Identifika(?:č|c)né\s+číslo(?:\s+organizácie)?)[:\s]*(\d[\d\s]{4,14}\d)",
        text,
        flags=re.IGNORECASE,
    )
    if not ico_match:
        return None

    digits = re.sub(r"\s+", "", ico_match.group(1))
    if not digits.isdigit():
        return None
    return digits.zfill(8)


def _extract_inline_partner_paragraph(text: str) -> tuple[str | None, str | None]:
    compact = re.sub(r"\s+", " ", text).strip()
    paragraph_match = re.search(
        r"(.+?),\s*so\s+s(?:í|i)dlom[:\s]+(.+?)(?:,\s*(?:IČO|ICO)\b|,\s*zapísaná|,\s*zastúpená|$)",
        compact,
        flags=re.IGNORECASE,
    )
    if not paragraph_match:
        return None, None

    name = paragraph_match.group(1).strip().lstrip(":- ").rstrip(",.")
    address = paragraph_match.group(2).strip().rstrip(",.")
    return (name or None), (address or None)


def extract_company_info(text: str) -> dict[str, str | None]:
    info: dict[str, str | None] = {"name": None, "ico": None, "legal_form": None, "address": None}

    normalized_text = unicodedata.normalize("NFC", text)
    partner_section = _extract_partner_section(normalized_text)
    source_text = partner_section or normalized_text

    legal_forms = [
        "spoločnosť s ručením obmedzeným",
        "s.r.o.",
        "s. r. o.",
        "akciová spoločnosť",
        "a.s.",
        "a. s.",
        "družstvo",
        "verejná obchodná spoločnosť",
        "v.o.s.",
        "v. o. s.",
        "komanditná spoločnosť",
        "k.s.",
        "k. s.",
        "štátny podnik",
        "š.p.",
        "š. p.",
        "príspevková organizácia",
        "nadácia",
        "občianske združenie",
        "nezisková organizácia",
    ]

    info["name"] = _extract_labeled_value(
        source_text,
        ["Obchodné meno", "Obchodne meno", "Názov", "Nazov"],
        multiline=False,
    )
    info["address"] = _extract_labeled_value(
        source_text,
        ["Sídlo", "Sidlo"],
        multiline=True,
    )
    info["legal_form"] = _extract_labeled_value(
        source_text,
        ["Právna forma", "Pravna forma"],
        multiline=False,
    )
    info["ico"] = _extract_ico(source_text)

    if not info["name"] or not info["address"]:
        inline_name, inline_address = _extract_inline_partner_paragraph(source_text)
        if inline_name and not info["name"]:
            info["name"] = inline_name
        if inline_address and not info["address"]:
            info["address"] = inline_address

    if not info["legal_form"]:
        source_lower = source_text.lower()
        for form in legal_forms:
            if form.lower() in source_lower:
                info["legal_form"] = form
                break

    if not info["name"] and not partner_section:
        name_match = re.search(r"(?:Obchodné\s+meno|Názov)[:\s]+([^\n]{3,100})", source_text)
        if name_match:
            info["name"] = name_match.group(1).strip().rstrip(",.")

    return info


def extract_company_info_from_pdf(text: str) -> dict[str, str | None]:
    return extract_company_info(text)

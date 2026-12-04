import argparse
import asyncio
import importlib
import logging
import re
import tempfile
import unicodedata
from datetime import date, datetime
from typing import Any
from urllib.parse import parse_qs, urlparse

sqlalchemy = importlib.import_module("sqlalchemy")
sqlalchemy_pg = importlib.import_module("sqlalchemy.dialects.postgresql")
sqlalchemy_asyncio = importlib.import_module("sqlalchemy.ext.asyncio")

select = sqlalchemy.select
insert = sqlalchemy_pg.insert
AsyncSession = sqlalchemy_asyncio.AsyncSession
async_sessionmaker = sqlalchemy_asyncio.async_sessionmaker

from app.database import AsyncSessionLocal
from app.models import Company, Document, KuvEntry, KuvType, Person
from app.parser.pdf_parser import extract_company_info_from_pdf, extract_text_from_pdf
from app.rpvs.client import RpvsClient

JsonDict = dict[str, Any]


class RpvsPipeline:
    def __init__(
        self,
        client: RpvsClient | None = None,
        session_factory: async_sessionmaker[AsyncSession] = AsyncSessionLocal,
        logger: logging.Logger | None = None,
    ) -> None:
        self.client = client
        self.session_factory = session_factory
        self.logger = logger or logging.getLogger("app.rpvs.pipeline")

    async def run(self, count: int = 500) -> dict[str, int]:
        stats = {
            "partners_processed": 0,
            "documents_found": 0,
            "pdfs_downloaded": 0,
            "failures": 0,
        }

        if self.client is None:
            async with RpvsClient() as client:
                await self._run_with_client(client, count, stats)
        else:
            await self._run_with_client(self.client, count, stats)

        self.logger.info(
            "rpvs pipeline completed partners_processed=%s documents_found=%s pdfs_downloaded=%s failures=%s",
            stats["partners_processed"],
            stats["documents_found"],
            stats["pdfs_downloaded"],
            stats["failures"],
        )
        return stats

    async def _run_with_client(self, client: RpvsClient, count: int, stats: dict[str, int]) -> None:
        skip, skiptoken = 0, None

        while stats["partners_processed"] < count:
            partners, next_link = await client.fetch_partner_ids(skip=skip, skiptoken=skiptoken)
            if not partners:
                break

            for partner_stub in partners:
                if stats["partners_processed"] >= count:
                    break
                try:
                    await self._process_partner(client, partner_stub, stats)
                    stats["partners_processed"] += 1
                except Exception:
                    stats["failures"] += 1
                    self.logger.exception("failed to process partner stub=%s", partner_stub)

            if not next_link:
                break

            skiptoken = parse_qs(urlparse(next_link).query).get("$skiptoken", [None])[0]
            if skiptoken:
                continue
            next_skip = self._extract_skip(next_link)
            if next_skip is None:
                break
            skip = next_skip

    async def _process_partner(self, client: RpvsClient, partner_stub: JsonDict, stats: dict[str, int]) -> None:
        partner_id = int(partner_stub["Id"])
        cislo_vlozky_raw = partner_stub.get("CisloVlozky")
        detail = await client.fetch_partner_detail(partner_id)

        pvs_list = detail.get("PartneriVerejnehoSektora") or []
        pvs_data: JsonDict = {}
        if pvs_list:
            active = [p for p in pvs_list if not p.get("PlatnostDo")]
            if active:
                pvs_data = active[-1]
            else:
                pvs_data = max(pvs_list, key=lambda p: p.get("PlatnostDo") or "")

            pvs_id = pvs_data.get("Id")
            if pvs_id:
                try:
                    pvs_detail = await client.fetch_pvs_entity_detail(int(pvs_id))
                    pvs_data = pvs_detail
                except Exception:
                    self.logger.warning("failed to fetch pvs detail pvs_id=%s", pvs_id)

        vymaz = detail.get("Vymaz")

        async with self.session_factory() as session:
            company_id, cislo_vlozky = await self._upsert_company(
                session=session,
                detail=detail,
                partner_id=partner_id,
                cislo_vlozky_raw=cislo_vlozky_raw,
                pvs_data=pvs_data,
                vymaz=vymaz,
            )

            kuv_rows = detail.get("KonecniUzivateliaVyhod") or []
            await self._upsert_kuv_entries(session=session, company_id=company_id, kuv_rows=kuv_rows)

            # Commit company + KÚV data first, before attempting document fetch
            await session.commit()

        # Attempt document fetch in a separate session context
        cislo_vlozky_int = self._to_int(cislo_vlozky)
        latest_doc = None
        if cislo_vlozky_int is not None:
            try:
                doc_rows = await client.fetch_document_ids(cislo_vlozky_int)
                stats["documents_found"] += len(doc_rows)
                latest_doc = self._latest_active_document(doc_rows)
            except Exception:
                stats["failures"] += 1
                self.logger.exception("failed to fetch document metadata cislo_vlozky=%s", cislo_vlozky_int)

        # If we found a document, fetch and save it
        if latest_doc is not None:
            doc_id = int(latest_doc["Id"])
            try:
                pdf_bytes = await client.fetch_document_pdf(doc_id)
                self._write_pdf_to_tmp(doc_id, pdf_bytes)
                stats["pdfs_downloaded"] += 1

                company_info: dict[str, str | None] = {"name": None, "ico": None, "legal_form": None, "address": None}
                try:
                    text = extract_text_from_pdf(pdf_bytes)
                    company_info = extract_company_info_from_pdf(text)
                except Exception:
                    self.logger.exception("failed to parse pdf for company fallback doc_id=%s", doc_id)

                async with self.session_factory() as session:
                    await self._upsert_document(
                        session=session,
                        company_id=company_id,
                        cislo_vlozky=str(cislo_vlozky),
                        doc_meta=latest_doc,
                    )
                    await self._apply_company_fallback(session, company_id, company_info)
                    await session.commit()
            except Exception:
                stats["failures"] += 1
                self.logger.exception("failed to fetch document pdf doc_id=%s", doc_id)

    async def _upsert_company(
        self,
        session: AsyncSession,
        detail: JsonDict,
        partner_id: int,
        cislo_vlozky_raw: object,
        pvs_data: JsonDict | None = None,
        vymaz: JsonDict | None = None,
    ) -> tuple[int, str]:
        pvs = pvs_data or {}

        name = str(pvs.get("ObchodneMeno") or detail.get("ObchodneMeno") or detail.get("Nazov") or "").strip()
        if not name:
            name = f"RPVS partner {partner_id}"

        ico = str(pvs.get("Ico") or detail.get("Ico") or detail.get("ICO") or "").strip()
        if not ico:
            ico = f"rpvs-{partner_id}"

        pravna_forma = pvs.get("PravnaForma")
        legal_form = None
        if isinstance(pravna_forma, dict):
            legal_form = pravna_forma.get("Meno")
        elif isinstance(pravna_forma, str):
            legal_form = pravna_forma
        if not legal_form:
            legal_form = detail.get("PravnaForma")
        if not legal_form:
            legal_form = self._infer_legal_form(name)

        adresa = pvs.get("Adresa")
        address_street = None
        address_city = None
        address_zip = None
        if isinstance(adresa, dict):
            street_parts: list[str] = []
            meno_ulice = adresa.get("MenoUlice")
            orientacne = adresa.get("OrientacneCislo")
            supisne = adresa.get("SupisneCislo")
            if meno_ulice:
                street_parts.append(str(meno_ulice))
            if orientacne:
                street_parts.append(str(orientacne))
            elif supisne:
                street_parts.append(str(supisne))
            address_street = " ".join(street_parts) if street_parts else None
            address_city = adresa.get("Mesto")
            address_zip = adresa.get("Psc")
        if not address_street:
            address_street = detail.get("AdresaUlica")
        if not address_city:
            address_city = detail.get("AdresaMesto")
        if not address_zip:
            address_zip = detail.get("AdresaPsc")

        registration_date = self._parse_date(pvs.get("PlatnostOd"))

        deletion_date = None
        if isinstance(vymaz, dict):
            deletion_date = self._parse_date(vymaz.get("Datum"))
        if not deletion_date:
            deletion_date = self._parse_date(pvs.get("PlatnostDo"))

        cislo_vlozky = str(detail.get("CisloVlozky") or cislo_vlozky_raw or "")
        values = {
            "ico": ico,
            "name": name,
            "legal_form": legal_form,
            "address_street": address_street,
            "address_city": address_city,
            "address_zip": address_zip,
            "registration_date": registration_date,
            "deletion_date": deletion_date,
            "rpvs_partner_id": partner_id,
            "cislo_vlozky": cislo_vlozky,
            "updated_at": datetime.utcnow(),
        }

        stmt = insert(Company).values(**values)
        stmt = stmt.on_conflict_do_update(index_elements=[Company.rpvs_partner_id], set_=values)
        stmt = stmt.returning(Company.id, Company.cislo_vlozky)
        row = (await session.execute(stmt)).one()
        return int(row[0]), str(row[1])

    async def _upsert_kuv_entries(self, session: AsyncSession, company_id: int, kuv_rows: list[JsonDict]) -> None:
        for kuv in kuv_rows:
            person_id = await self._upsert_person(session, kuv)
            valid_from = self._parse_date(kuv.get("PlatnostOd"))
            valid_to = self._parse_date(kuv.get("PlatnostDo"))

            existing = await session.execute(
                select(KuvEntry.id).where(
                    KuvEntry.company_id == company_id,
                    KuvEntry.person_id == person_id,
                    KuvEntry.valid_from == valid_from,
                    KuvEntry.valid_to == valid_to,
                )
            )
            if existing.scalar_one_or_none() is not None:
                continue

            session.add(
                KuvEntry(
                    company_id=company_id,
                    person_id=person_id,
                    kuv_type=KuvType.UNKNOWN,
                    valid_from=valid_from,
                    valid_to=valid_to,
                )
            )

    async def _upsert_person(self, session: AsyncSession, kuv: JsonDict) -> int:
        first_name = str(kuv.get("Meno") or "").strip()
        last_name = str(kuv.get("Priezvisko") or "").strip()
        dob = self._parse_date(kuv.get("DatumNarodenia"))
        dedup_key = self._build_dedup_key(first_name, last_name, dob)
        title_prefix = kuv.get("TitulPred")
        title_suffix = kuv.get("TitulZa")
        is_public_official = bool(kuv.get("JeVerejnyCinitel") or False)

        insert_stmt = insert(Person).values(
            first_name=first_name or "",
            last_name=last_name or "",
            dob=dob,
            title_prefix=title_prefix,
            title_suffix=title_suffix,
            dedup_key=dedup_key,
            is_public_official=is_public_official,
        )
        insert_stmt = insert_stmt.on_conflict_do_nothing(index_elements=[Person.dedup_key]).returning(Person.id)
        inserted = await session.execute(insert_stmt)
        person_id = inserted.scalar_one_or_none()
        if person_id is not None:
            return int(person_id)

        existing = await session.execute(select(Person.id).where(Person.dedup_key == dedup_key))
        existing_id = existing.scalar_one()
        return int(existing_id)

    async def _upsert_document(
        self,
        session: AsyncSession,
        company_id: int,
        cislo_vlozky: str,
        doc_meta: JsonDict,
    ) -> None:
        valid_from = self._parse_date(doc_meta.get("PlatnyOd"))
        valid_to = self._parse_date(doc_meta.get("PlatnyDo"))
        doc_id = int(doc_meta["Id"])

        stmt = insert(Document).values(
            company_id=company_id,
            rpvs_doc_id=doc_id,
            cislo_vlozky=cislo_vlozky,
            valid_from=valid_from,
            valid_to=valid_to,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=[Document.rpvs_doc_id],
            set_={
                "company_id": company_id,
                "cislo_vlozky": cislo_vlozky,
                "valid_from": valid_from,
                "valid_to": valid_to,
            },
        )
        await session.execute(stmt)

    async def _apply_company_fallback(
        self,
        session: AsyncSession,
        company_id: int,
        company_info: dict[str, str | None],
    ) -> None:
        company_result = await session.execute(select(Company).where(Company.id == company_id))
        company = company_result.scalar_one_or_none()
        if company is None:
            return

        if company_info["ico"] and (not company.ico or company.ico.startswith("rpvs-")):
            company.ico = company_info["ico"]
        if company_info["name"] and (not company.name or company.name.startswith("RPVS partner")):
            company.name = company_info["name"]
        if company_info["legal_form"] and not company.legal_form:
            company.legal_form = company_info["legal_form"]
        if company_info.get("address"):
            addr = str(company_info["address"]).strip()
            if addr:
                if not company.address_street:
                    zip_match = re.search(r"(\d{3}\s?\d{2})\s+(.+)", addr)
                    if zip_match:
                        street_part = addr[: zip_match.start()].rstrip(", ")
                        if not company.address_zip:
                            company.address_zip = zip_match.group(1).replace(" ", "")
                        if not company.address_city:
                            company.address_city = zip_match.group(2).rstrip(", ").split(",")[0].strip()
                        if street_part:
                            company.address_street = street_part
                    else:
                        company.address_street = addr

    @staticmethod
    def _build_dedup_key(first_name: str, last_name: str, dob: date | None) -> str:
        dob_str = dob.isoformat() if dob else ""
        return unicodedata.normalize("NFC", f"{first_name.lower().strip()} {last_name.lower().strip()} {dob_str}")

    @staticmethod
    def _infer_legal_form(name: str) -> str | None:
        lower = name.lower().strip()
        if (
            lower.endswith("s.r.o.")
            or lower.endswith("s. r. o.")
            or ", spol. s r.o." in lower
            or ", spol. s r. o." in lower
        ):
            return "Spoločnosť s ručením obmedzeným"
        if lower.endswith("a.s.") or lower.endswith("a. s."):
            return "Akciová spoločnosť"
        if "družstv" in lower:
            return "Družstvo"
        if "k.s." in lower or "k. s." in lower:
            return "Komanditná spoločnosť"
        if "v.o.s." in lower or "v. o. s." in lower:
            return "Verejná obchodná spoločnosť"
        return None

    @staticmethod
    def _extract_skip(next_link: str) -> int | None:
        parsed = urlparse(next_link)
        skip_values = parse_qs(parsed.query).get("$skip")
        if not skip_values:
            return None
        try:
            return int(skip_values[0])
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _parse_date(value: object) -> date | None:
        if value is None or value == "":
            return None
        if isinstance(value, date) and not isinstance(value, datetime):
            return value
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return None
            candidate = raw[:10]
            try:
                return date.fromisoformat(candidate)
            except ValueError:
                return None
        return None

    @staticmethod
    def _to_int(value: object) -> int | None:
        if value is None or value == "":
            return None
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        if isinstance(value, str):
            try:
                return int(value)
            except ValueError:
                return None
        return None

    @staticmethod
    def _latest_active_document(doc_rows: list[JsonDict]) -> JsonDict | None:
        if not doc_rows:
            return None
        active = [row for row in doc_rows if row.get("PlatnyDo") in (None, "")]
        if active:
            return max(active, key=lambda row: row.get("PlatnyOd") or "")
        return max(doc_rows, key=lambda row: row.get("PlatnyOd") or "")

    @staticmethod
    def _write_pdf_to_tmp(doc_id: int, content: bytes) -> str:
        with tempfile.NamedTemporaryFile(mode="wb", suffix=f"_{doc_id}.pdf", prefix="rpvs_", dir="/tmp", delete=False) as f:
            f.write(content)
            return f.name


async def _async_main(count: int) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    pipeline = RpvsPipeline()
    await pipeline.run(count=count)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m app.rpvs.pipeline")
    parser.add_argument("--count", type=int, default=500)
    args = parser.parse_args()
    return asyncio.run(_async_main(count=args.count))


if __name__ == "__main__":
    raise SystemExit(main())

import importlib

from app.api.limiting import limiter
from app.database import get_db
from app.models.company import Company
from app.models.person import Person
from app.models.kuv_entry import KuvEntry
from app.schemas.graph import EdgeData, GraphEdge, GraphNode, GraphResponse, NodeData

_fastapi = importlib.import_module("fastapi")
APIRouter = _fastapi.APIRouter
Depends = _fastapi.Depends
HTTPException = _fastapi.HTTPException
Request = _fastapi.Request
select = importlib.import_module("sqlalchemy").select
selectinload = importlib.import_module("sqlalchemy.orm").selectinload


router = APIRouter(tags=["graph"])


@router.get("/graph/{company_id}", response_model=GraphResponse)
@limiter.limit("100/minute")
async def get_company_graph(
    request: Request,
    company_id: int,
    db=Depends(get_db),
) -> GraphResponse:
    company_stmt = (
        select(Company)
        .where(Company.id == company_id)
        .options(selectinload(Company.kuv_entries))
    )
    base_company = (await db.execute(company_stmt)).scalar_one_or_none()
    if not base_company:
        raise HTTPException(status_code=404, detail="Company not found")

    person_ids = [entry.person_id for entry in base_company.kuv_entries]

    base_person_rows = []
    if person_ids:
        base_person_rows = (
            await db.execute(
                select(Person.id, Person.first_name, Person.last_name)
                .where(Person.id.in_(person_ids))
            )
        ).all()
    base_person_map = {
        person_id: {"first_name": first_name, "last_name": last_name}
        for person_id, first_name, last_name in base_person_rows
    }

    person_entries_stmt = select(KuvEntry)
    if person_ids:
        person_entries_stmt = person_entries_stmt.where(KuvEntry.person_id.in_(person_ids))
    person_entries_stmt = person_entries_stmt.options(selectinload(KuvEntry.source_document))
    person_entries = (await db.execute(person_entries_stmt)).scalars().all() if person_ids else []

    company_ids_for_entries = {
        entry.company_id for entry in person_entries if entry.company_id is not None
    }
    company_by_id = {}
    if company_ids_for_entries:
        related_companies = (
            await db.execute(select(Company).where(Company.id.in_(sorted(company_ids_for_entries))))
        ).scalars().all()
        company_by_id = {company.id: company for company in related_companies}

    all_person_ids = sorted({entry.person_id for entry in person_entries})
    all_person_rows = []
    if all_person_ids:
        all_person_rows = (
            await db.execute(
                select(Person.id, Person.first_name, Person.last_name)
                .where(Person.id.in_(all_person_ids))
            )
        ).all()
    all_person_map = {
        person_id: {"first_name": first_name, "last_name": last_name}
        for person_id, first_name, last_name in all_person_rows
    }

    nodes_map: dict[str, GraphNode] = {}
    edges_map: dict[tuple[str, str, str], GraphEdge] = {}

    company_node_id = f"c-{base_company.id}"
    nodes_map[company_node_id] = GraphNode(
        data=NodeData(id=company_node_id, label=base_company.name, type="company")
    )

    for entry in base_company.kuv_entries:
        person_node_id = f"p-{entry.person_id}"
        person_data = base_person_map.get(entry.person_id) or all_person_map.get(entry.person_id)
        if not person_data:
            continue
        nodes_map[person_node_id] = GraphNode(
            data=NodeData(
                id=person_node_id,
                label=f"{person_data['first_name']} {person_data['last_name']}",
                type="person",
                kuv_type=entry.kuv_type.value,
            )
        )
        edge_key = (person_node_id, company_node_id, "kuv")
        edges_map[edge_key] = GraphEdge(
            data=EdgeData(source=person_node_id, target=company_node_id, relationship="kuv")
        )

    for entry in person_entries:
        person_node_id = f"p-{entry.person_id}"
        company_obj = company_by_id.get(entry.company_id)
        if not company_obj:
            continue

        company2_node_id = f"c-{company_obj.id}"
        person_data = all_person_map.get(entry.person_id)
        if not person_data:
            continue

        if company2_node_id not in nodes_map:
            nodes_map[company2_node_id] = GraphNode(
                data=NodeData(id=company2_node_id, label=company_obj.name, type="company")
            )
        if person_node_id not in nodes_map:
            nodes_map[person_node_id] = GraphNode(
                data=NodeData(
                    id=person_node_id,
                    label=f"{person_data['first_name']} {person_data['last_name']}",
                    type="person",
                    kuv_type=entry.kuv_type.value,
                )
            )

        edge_key = (person_node_id, company2_node_id, "kuv")
        edges_map[edge_key] = GraphEdge(
            data=EdgeData(source=person_node_id, target=company2_node_id, relationship="kuv")
        )

    return GraphResponse(nodes=list(nodes_map.values()), edges=list(edges_map.values()))

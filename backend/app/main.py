from contextlib import asynccontextmanager
import importlib

from app.api import companies, graph, persons, red_flags, stats
from app.api.limiting import limiter
from app.database import engine, get_db
from app.models.company import Company
from app.models.kuv_entry import KuvEntry
from app.models.red_flag import RedFlag

_fastapi = importlib.import_module("fastapi")
Depends = _fastapi.Depends
FastAPI = _fastapi.FastAPI
Request = _fastapi.Request
CORSMiddleware = importlib.import_module("fastapi.middleware.cors").CORSMiddleware
_rate_limit_exceeded_handler = importlib.import_module("slowapi")._rate_limit_exceeded_handler
RateLimitExceeded = importlib.import_module("slowapi.errors").RateLimitExceeded
func = importlib.import_module("sqlalchemy").func
select = importlib.import_module("sqlalchemy").select


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title="KÚV Transparency Tool API",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(companies.router, prefix="/api/v1")
app.include_router(persons.router, prefix="/api/v1")
app.include_router(red_flags.router, prefix="/api/v1")
app.include_router(graph.router, prefix="/api/v1")
app.include_router(stats.router, prefix="/api/v1")


@app.get("/")
@limiter.limit("100/minute")
async def root(request: Request):
    return {"status": "ok"}


@app.get("/health")
@limiter.limit("100/minute")
async def health(request: Request, db=Depends(get_db)):
    companies_count = (await db.execute(select(func.count(Company.id)))).scalar_one()
    kuv_count = (await db.execute(select(func.count(KuvEntry.id)))).scalar_one()
    red_flags_count = (await db.execute(select(func.count(RedFlag.id)))).scalar_one()

    return {
        "status": "ok",
        "version": "1.0.0",
        "companies_count": companies_count,
        "kuv_count": kuv_count,
        "red_flags_count": red_flags_count,
    }

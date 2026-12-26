from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import CORS_ORIGINS
from sqlalchemy import inspect, text

from .db import Base, SessionLocal, engine
from .routers import auth_settings, clients, dashboard, ideas, invoices, portal, quotations, training, work
from .seed import seed

# Columns added after the first release. create_all() makes new tables but never changes
# existing ones, so add any missing column here (safe to run on every start).
NEW_COLUMNS = {
    "clients": {"departments": "JSON"},
}


def upgrade_schema() -> bool:
    """Add missing columns. Returns True when the client departments column was just added."""
    insp = inspect(engine)
    added_departments = False
    for table, cols in NEW_COLUMNS.items():
        if not insp.has_table(table):
            continue
        have = {c["name"] for c in insp.get_columns(table)}
        for name, sql_type in cols.items():
            if name not in have:
                with engine.begin() as conn:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}"))
                added_departments = added_departments or (table, name) == ("clients", "departments")
    return added_departments


def link_existing_trainings(db) -> None:
    """One-time: give trainings made before client linking a client, so they appear under Clients."""
    from sqlalchemy import select

    from . import models as m
    from .services import add_department, find_or_create_client

    for t in db.scalars(select(m.Training)).all():
        c = db.get(m.Client, t.client_id) if t.client_id else None
        if c is None:
            c = find_or_create_client(db, t.name, contact_name=t.contact_name, email=t.contact_email,
                                      phone=t.contact_phone, city=t.area,
                                      industry="Education" if t.kind == "college" else "")
            t.client_id = c.id
        add_department(c, t.kind)
    db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    just_added = upgrade_schema()
    with SessionLocal() as db:
        seed(db)
        if just_added:
            link_existing_trainings(db)
    yield


app = FastAPI(title="Manima Client Hub", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth_settings, clients, quotations, invoices, training, work, ideas, dashboard, portal):
    app.include_router(r.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}

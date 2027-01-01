from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.db import engine
from app.models import Base
from app.routes.complaints import router as complaints_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Municipal Complaints API",
    version="0.1.0",
    description="Quickstart REST service for citizen grievance tracking, ward filtering, and SLA monitoring.",
    lifespan=lifespan,
)
app.include_router(complaints_router)


@app.get("/health")
def health():
    return {"status": "ok"}

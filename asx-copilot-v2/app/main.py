from fastapi import FastAPI
from app.db import Base, engine
from app.api.routes import router
from app.jobs.scheduler import start_scheduler

app = FastAPI(title="ASX Copilot API", version="0.2")

@app.on_event("startup")
async def on_startup():
    Base.metadata.create_all(bind=engine)
    start_scheduler()

app.include_router(router, prefix="/api")

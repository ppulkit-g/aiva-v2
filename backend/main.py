from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.auth import init_firebase
from backend.core.database import async_session_maker, init_db
from backend.repositories.agent_repo import AgentRepo
from backend.routers import (
    agent_router,
    auth_router,
    call_router,
    device_router,
    schedule_router,
)
from backend.services.scheduler_service import scheduler_service


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_firebase()
    await init_db()
    async with async_session_maker() as db:
        await AgentRepo(db).seed_system_agents()
    scheduler_service.start()
    yield
    scheduler_service.shutdown()


app = FastAPI(title="AIVA v2 Control Plane", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(device_router.router)
app.include_router(agent_router.router)
app.include_router(call_router.router)
app.include_router(schedule_router.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
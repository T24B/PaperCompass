import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI

from src.api.routers import create_sessions_router
from src.repositories.sessions.base import SessionRepository
from src.repositories.sessions.sqlite import SQLiteSessionRepository

logger=logging.getLogger(__name__)

def create_app(sessions_repo:SessionRepository|None=None)->FastAPI:
    @asynccontextmanager
    async def lifespan(_:FastAPI):
        try:
            yield
        finally:
            pass

    sessions_repo = sessions_repo or SQLiteSessionRepository()

    app=FastAPI(title="Paper Compass API",lifespan=lifespan)
    app.include_router(create_sessions_router(sessions_repo))
    logger.info("FastAPI应用创建完成")
    return app
from fastapi import APIRouter,Request

from src.models.sessions import JsonObject
from src.repositories.sessions.base import SessionRepository
from src.services.sessions import list_sessions, create_session, delete_session


def create_sessions_router(repo:SessionRepository)->APIRouter:
    router = APIRouter(prefix="/api/sessions",tags=["sessions"])

    @router.get("")
    async def get_sessions():
        return list_sessions(repo)  #{"sessions":}

    @router.post("",status_code=201)
    async def post_session(request:Request):
        return create_session(repo,await _json_body(request))

    @router.delete("/{session_id}")
    async def remove_session(session_id:str)->JsonObject:
        return delete_session(repo,session_id)

    return router

async def _json_body(request:Request)->JsonObject:
    """读取Json Body"""
    try:
        payload=await request.json()
    except Exception:
        return {}
    if payload is None:
        return {}
    if not isinstance(payload,dict):
        raise ValueError("request body must be a JsonObject")
    return payload
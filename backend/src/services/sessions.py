from src.models.sessions import JsonObject
from src.repositories.sessions.base import SessionRepository

def list_sessions(repo:SessionRepository)->JsonObject:
    return {"sessions":repo.list()}

def create_session(repo:SessionRepository,body:JsonObject|None=None)->JsonObject:
    body = body or {}
    record=repo.create(title=str(body.get("title") or "New chat"),workspace_scope=body.get("workspace_scope"))
    return {"session":record.summary()}

def delete_session(repo:SessionRepository,session_id:str)->JsonObject:
    repo.delete(session_id)
    return {"deleted":True,"id":session_id}
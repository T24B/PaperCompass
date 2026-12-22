import copy
import json
import logging
import shutil
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from src.models.sessions import utc_now, SessionRecord, JsonObject
from src.repositories.sessions.base import SessionRepository, SessionError
from src.utils.readable_id import create_readable_id

logger=logging.getLogger(__name__)

class SessionStoreBackend:
    """基于 SQLite 与文件系统的会话存储后端。"""

    def __init__(self,storage_root:Path|str):
        """初始化持久后端，确保基础目录与表结构存在"""
        self.storage_root = Path(storage_root)  #根目录
        self.storage_root.mkdir(parents=True, exist_ok=True)

        self.database_path=self.storage_root / "sessions_store.db"  #数据库目录

        self.sessions_dir=self.storage_root / "sessions"  #存放会话相关数据目录
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

        self._initialize_schema()

    #------------------------------连接SQLite---------------------
    def _connect(self)->sqlite3.Connection:
        """SQLite连接 开启外键检查约束与行字典访问"""
        connection=sqlite3.connect(self.database_path)
        connection.row_factory=sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    @contextmanager
    def _connection(self):
        """提供会自动关闭的SQlite连接上下文"""
        connection=self._connect()
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    #-------------------------初始化数据库-------------------------
    def _initialize_schema(self):
        """初始化SQLite表结构与必要索引"""
        with self._connection() as connection:
            connection.execute("PRAGMA journal_mode=WAL")  #SQLite的日志模式切换为预写式日志,让读操作和写操作可以并发进行，互不阻塞
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    status TEXT NOT NULL,
                    last_message_at TEXT,
                    summary_text TEXT NOT NULL DEFAULT '',
                    run_started_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_sessions_updated_at ON sessions(updated_at DESC);
                CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
                """
            )

    #----------------------会话操作（get,list,create,delete）-----------------
    def get_session(self, session_id: str) -> JsonObject | None:
        with self._connection() as connection:
            row = connection.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            return None
        return self._row_to_session(row)

    def list_sessions(self)->list[JsonObject]:
        with self._connection() as connection:
            rows=connection.execute("SELECT * FROM sessions ORDER BY updated_at DESC").fetchall()
        return [self._row_to_session(row) for row in rows]

    def create_session(
            self,
            session_id:str,
            user_id:str,
            title:str,
            created_at: str,
            updated_at: str,
            workspace_scope: JsonObject | None,  #该字段在表中已存入metadata
            metadata:JsonObject | None=None,
            status:str="created"
    ):
        payload=dict(metadata or {})
        payload.setdefault("schema_version",1)
        payload["workspace_scope"]=workspace_scope
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO sessions(id,user_id,title,created_at,updated_at,metadata,status,last_message_at,summary_text,run_started_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?)
                """,
                (session_id,user_id,title,created_at,updated_at,self._dump_json(payload),status,None,"",None)
            )
        self.ensure_session_layout(session_id)

    def delete_session(self, session_id: str):
        """删除指定会话的数据库记录和文件系统目录。"""
        with self._connection() as connection:
            connection.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        session_dir = self.sessions_dir / session_id
        if session_dir.exists():
            shutil.rmtree(session_dir)

    #------------------------内部使用的工具函数-------------------
    def _load_json(self,payload:str|None)->JsonObject:
        """将JSON本本安全反序列化为字典"""
        if not payload:
            return {}
        loaded=json.loads(payload)
        return loaded if isinstance(loaded,dict) else {}

    def _dump_json(self,payload:JsonObject)->str:
        """将字典安全序列化为JSON"""
        return json.dumps(payload,ensure_ascii=False,sort_keys=True)

    def _row_to_session(self,row:sqlite3.Row)->JsonObject:
        """把session表记录转换成更易消费的字典结构。"""
        metadata=self._load_json(row["metadata"])
        return {
            "id":row["id"],
            "user_id":row["user_id"],
            "title":row["title"],
            "created_at":row["created_at"],
            "updated_at":row["updated_at"],
            "metadata":metadata,
            "last_message_at": row["last_message_at"],
            "summary_text": row["summary_text"],
            "run_started_at": row["run_started_at"],
            "workspace_scope": metadata.get("workspace_scope"),
        }

    def ensure_session_layout(self,session_id:str)->Path:
        """确保会话目录及其子目录存在，并返回会话根目录。"""
        session_dir=self.sessions_dir / session_id
        (session_dir/"artifacts").mkdir(parents=True, exist_ok=True)
        (session_dir / "exports").mkdir(parents=True, exist_ok=True)
        (session_dir / "snapshots").mkdir(parents=True, exist_ok=True)
        events_file=session_dir/"events.jsonl"
        if not events_file.exists():
            events_file.touch()  #创建空文件
        return session_dir

class SQLiteSessionRepository(SessionRepository):
    """调用SessionStoreBackend的方法实现逻辑"""
    def __init__(
            self,
            initial:list[JsonObject]|None=None,
            storage_root:Path|str|None=None,
            backend:SessionStoreBackend|None=None,
            default_user_id:str="local-user"
    ):
        self.default_user_id=default_user_id
        self.backend=backend or SessionStoreBackend(storage_root or Path("data"))
        logger.info("会话仓储初始化完成",extra={"storage_root":str(self.backend.storage_root.resolve())})

    #------------------------会话操作(get,list,create)----------------------

    def get(self,id:str)->SessionRecord:
        """根据会话键获取会话记录。"""
        raw_session = self.backend.get_session(id)
        if raw_session is None:
            logger.warning("会话不存在", extra={"session_id": id})
            raise SessionError(f"session not found: {id}", 404)
        return self._hydrate_record(raw_session)

    def list(self) ->list[JsonObject]:
        return [self._hydrate_record(item).summary() for item in self.backend.list_sessions()]

    def create(self,title:str="New chat",workspace_scope:JsonObject | None=None)->SessionRecord:
        id=create_readable_id()
        now=utc_now()
        self.backend.create_session(
            session_id=id,
            user_id=self.default_user_id,
            title=title,
            created_at=now,
            updated_at=now,
            workspace_scope=copy.deepcopy(workspace_scope),
            metadata={"schema_version": 1},
            status="created",
        )
        logger.info("创建新会话", extra={"session_id": id, "title": title})
        return self.get(id)

    def delete(self,session_id:str):
        self.get(session_id)
        self.backend.delete_session(session_id)
        logger.info("删除会话", extra={"session_id": session_id})

    #--------------------------工具函数------------------
    def _hydrate_record(self,payload:JsonObject)->SessionRecord:
        return SessionRecord(
            id=payload["id"],
            user_id=str(payload.get("user_id") or self.default_user_id),
            title=str(payload.get("title") or "New chat"),
            created_at=str(payload.get("created_at") or utc_now()),
            updated_at=str(payload.get("updated_at") or utc_now()),
            metadata=copy.deepcopy(payload.get("metadata") or {}),
            status=str(payload.get("status") or "created"),
            last_message_at=payload.get("last_message_at"),
            summary_text=str(payload.get("summary") or ""),
            run_started_at=payload.get("run_started_at"),
            workspace_scope=copy.deepcopy(payload.get("workspace_scope")),
        )
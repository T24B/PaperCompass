import copy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

JsonObject=dict[str,Any]  #Json转对象后的数据类型

def utc_now():
    """返回当前UTC时间的ISO字符串"""
    return datetime.now(timezone.utc).isoformat()

@dataclass(slots=True)  #禁止动态添加属性
class SessionRecord:
    """
    单个会话的聚合视图模型
    用于承载会话详情的统一内存表示
    """
    id:str
    user_id:str="local-user"
    title:str="New chat"
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)
    metadata: JsonObject = field(default_factory=dict)
    status: str = "created"
    last_message_at: str | None = None
    summary_text: str = ""
    run_started_at: str | None = None
    workspace_scope: JsonObject | None = None

    messages: list[JsonObject] = field(default_factory=list)
    events: list[JsonObject] = field(default_factory=list)
    artifacts: list[JsonObject] = field(default_factory=list)

    def summary(self)->JsonObject:
        """返回适合会话列表展示的摘要信息。"""
        last_message = self.messages[-1]["content"] if self.messages else self.summary_text
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "workspace_scope": copy.deepcopy(self.workspace_scope),
            "status": self.status,
            "last_message_at": self.last_message_at,
            "preview": (last_message or "")[:120],
            "run_started_at": self.run_started_at,
        }
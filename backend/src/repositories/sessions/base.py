from abc import ABC, abstractmethod

from src.models.sessions import SessionRecord, JsonObject


class SessionError(Exception):
    """表示会话相关的可预期业务异常。

    仓储层（会话不存在）和服务层（回合不存在、重复运行等）都会抛出它，
    所以定义在两层共同依赖的这里。原先它定义在服务层，仓储层只能反向导入，
    与 `src.services.sessions` 形成依赖导入顺序的循环导入。
    `src.services.sessions` 仍然对外转发这个名字，既有的导入写法全部继续有效。
    """

    def __init__(self, message: str, status: int = 400):
        """保存错误信息和对应的 HTTP 状态码。"""

        super().__init__(message)
        self.status = status

class SessionRepository(ABC):
    """
    会话仓储抽象接口

    可以派生子类SQLite,Mysql等
    只需要继承该接口然后实现抽象方法
    """

    @abstractmethod
    def list(self)->list[JsonObject]:
        """返回会话摘要列表"""

    @abstractmethod
    def create(self,title:str="New chat",workspace_scope:JsonObject|None=None)->SessionRecord:
        """创建新的会话记录"""

    @abstractmethod
    def delete(self,session_id:str):
        """删除指定会话"""
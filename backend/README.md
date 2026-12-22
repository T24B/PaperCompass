routers调用services里的方法

SessionRepository为抽象类
SQLiteSessionRepository继承抽象类实现方法，处理逻辑由SessionStoreBackend实现

services调用SessionRepository的接口，传入不同实现类达到无痛切换

_row_to_session:Row->JsonObject
_hydrate_record:JsonObject->SessionRecord

routers.sessions.get_sessions()
    ->services.sessions.list_sessions    return {"sessions":list[JsonObject]}
        ->(媒介)repository.base.SessionRepository.list
            ->repository.sqlite.SQLiteSessionRepository.list    return list[JsonObject](JsonObject->(_hydrate_record)SessionRecord->(summary)JsonObject)  总结了一下
                ->repository.sqlite.SessionStoreBackend.list_sessions    return list[JsonObject](Row->(_row_to_session)JsonObject)

routers.sessions.post_session()
    ->services.sessions.create_session    return {"session":JsonObject}
        ->repository.base.SessionRepository.create
            ->repository.sqlite.SQLiteSessionRepository.create    return SessionRecord
                ->repository.sqlite.SQLiteSessionRepository.get    return SessionRecord(JsonObject->(_hydrate_record)SessionRecord)
                    ->repository.sqlite.SessionStoreBackend.get_session    return JsonObject(Row->(_row_to_session)JsonObject)

routers.sessions.remove_session()
    ->services.sessions.delete_session()    return JsonObject
        ->repository.base.SessionRepository.delete
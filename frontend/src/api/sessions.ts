import type {SessionCreatePayload, SessionListPayload} from "@/types/sessions.ts";

type JsonObject=Record<string,unknown>  //键为string,值为unknown的字典

//Error上添加了个status字段
export class ApiRequestError extends Error{
    status:number
    constructor(message:string,status:number) {
        super(message)
        this.name="ApiRequestError"
        this.status=status
    }
}

async function request<T>(path:string,init?:RequestInit):Promise<T>{
    //若headers在前且init里定义了headers,那么最后发起请求就没有Content-Type了
    const response=await fetch(path,{
        ...init,
        headers:{
            "Content-Type":"application/json",
            ...(init?.headers ?? {})
        },
    })
    //data是错误类型或者T
    const data=(await response.json().catch(()=>{})) as {
        error?:{message?:string}
        detail?:string | {message?:string}
    }&T

    if(!response.ok){
        const detailMessage=typeof data.detail==="string" ? data.detail : data.detail?.message
        throw new ApiRequestError(data.error?.message || detailMessage || "请求失败",response.status)
    }
    return data as T
}

export function listSessions():Promise<SessionListPayload>{
    return request<SessionListPayload>("/api/sessions")
}

export function createSession(payload?:JsonObject):Promise<SessionCreatePayload>{
    return request<SessionCreatePayload>('/api/sessions',{
        method:"POST",
        body:JSON.stringify(payload ?? {})
    })
}

export function deleteSession(sessionKey:string):Promise<{deleted:boolean;id:string}>{
    return request<{deleted:boolean;id:string}>(`/api/sessions/${encodeURIComponent(sessionKey)}`,{
        method:"DELETE"
    })
}
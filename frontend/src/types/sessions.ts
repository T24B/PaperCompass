export interface SessionSummary{
    id:string
    title:string
    updated_at:string
    status:SessionStatus
}

export type SessionStatus=
    | "created"
    | "running"
    | "cancel_requested"
    | "cancelled"
    | "completed"
    | "failed"

//查询session列表的后端返回值
export interface SessionListPayload{
    sessions:SessionSummary[]
}

//创建session的后端返回值
export interface SessionCreatePayload{
    session:SessionSummary
}
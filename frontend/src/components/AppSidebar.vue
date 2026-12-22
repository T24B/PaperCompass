<script setup lang="ts">
import {ChevronLeft,LoaderCircle,Plus,History,Trash2,MessageSquareText} from 'lucide-vue-next'
import type {SessionStatus, SessionSummary} from "@/types/sessions.ts";
import {computed} from "vue";

const props=defineProps<{
  collapsed:boolean
  sessions:SessionSummary[]
  creatingSession:boolean
  loadingSessions:boolean
  selectedKey:string
}>()
const emit=defineEmits<{
  toggle:[]
  "create-session":[]
  "select-session":[sessionKey:string]
  "remove-session":[sessionKey:string]
}>()

//将sessions按时间分组
const groupedSessions=computed(()=>{
  const groups=[
      {key:"today",label:"今天",sessions:[] as SessionSummary[]},
      {key:"week",label:"本周",sessions:[] as SessionSummary[]},
      {key:"earlier",label:"更早",sessions: [] as SessionSummary[]}
  ]
  for(const session of props.sessions){
    const bucket=sessionBucket(session.updated_at)
    const group=groups.find((item)=>item.key===bucket) ?? groups[2]!  //groups[2]!-->断言groups[2]!=undefined
    group.sessions.push(session)
  }
  return groups.filter((group)=>group.sessions.length>0)   //只返回sessions不为空的组
})
const compactSessions=computed(()=>props.sessions.slice(0,6))

//根据时间返回today,week,earlier
function sessionBucket(value:string){
  //getTime获取时间戳
  const updatedAt=new Date(value)
  if(Number.isNaN(updatedAt.getTime())) return "earlier"  //value为非法时间字符串
  const now=new Date()
  const todayStart=new Date(now.getFullYear(),now.getMonth(),now.getDate()).getTime()  //今天零点时间戳
  const updatedStart=new Date(updatedAt.getFullYear(),updatedAt.getMonth(),updatedAt.getDate()).getTime()  //update当天零点时间戳
  const dayGap=Math.floor((todayStart-updatedStart)/86_400_400)
  if(dayGap<=0) return "today"
  if(dayGap<7) return "week"
  return "earlier"
}

function statusLabel(status:SessionStatus){
  if(status==="running") return "运行中"
  if (status === "cancel_requested") return "正在停止"
  if (status === "cancelled") return "已停止"
  if (status === "completed") return "已完成"
  if (status === "failed") return "失败"
  return "未开始"
}

function formatUpdatedAt(value:string){
  const date=new Date(value)
  if(Number.isNaN(date.getTime())) return "刚刚"
  const now=new Date()
  if(date.toDateString()===now.toDateString()){  //toDateString只比较年月日
    return new Intl.DateTimeFormat("zh-CN",{hour:"2-digit",minute:"2-digit"}).format(date)
  }
  return new Intl.DateTimeFormat("zh-CN", { month: "short", day: "numeric" }).format(date)
}
</script>

<template>
  <aside class="sidebar">
    <div class="sidebar-head">
      <RouterLink to="/sessions" class="brand-lockup" aria-label="Pager Compass 首页">
        <span class="brand-mark">PC</span>
        <span class="brand-copy"><strong>Paper Compass</strong></span>
      </RouterLink>
      <button
          class="icon-button sidebar-collapse-button"
          type="button"
          :aria-label="collapsed ? '展开导航' : '收起导航'"
          @click="emit('toggle')"
      >
        <ChevronLeft :size="15" :class="{rotated:collapsed}"/>
      </button>
    </div>

    <button
        class="sidebar-new-research"
        type="button"
        :disabled="creatingSession"
        :aria-label="creatingSession?'正在创建研究':'新建研究'"
        @click="emit('create-session')"
    >
      <LoaderCircle v-if="creatingSession" class="spinning" :size="15"/>
      <Plus v-else :size="16"/>
      <span v-if="!collapsed">新建研究</span>
    </button>

    <section class="sidebar-history" aria-label="历史会话">
      <div v-if="!collapsed" class="sidebar-history-head">
        <h2>最近研究</h2>
      </div>
      <div v-if="collapsed" class="sidebar-history-compact">
        <button
            v-for="session in compactSessions"
            :key="session.id"
            class="sidebar-session-mini"
            type="button"
            :data-status="session.status"
            :aria-label="`打开会话:${session.title}`"
        >
          <MessageSquareText :size="16"/>
        </button>
      </div>
      <template v-else>
        <div v-if="loadingSessions" class="sidebar-history-state">
          <LoaderCircle class="spinning" :size="16"/>
          <span>正在加载历史...</span>
        </div>
        <div v-else-if="!sessions.length" class="sidebar-history-state">
          <History :size="16"/>
          <span>暂无历史，先开始一个研究主题。</span>
        </div>
        <div v-else class="sidebar-session-list">
          <div v-for="group in groupedSessions" :key="group.key" class="sidebar-session-group">
            <span class="sidebar-session-group-title">{{group.label}}</span>
            <div
                v-for="session in group.sessions"
                :key="session.id"
                class="sidebar-session-item"
                role="button"
                :data-status="session.status"
                tabindex="0"
                :class="{active:session.id===selectedKey}"
                @click="emit('select-session',session.id)"
                @keydown.enter.prevent="emit('select-session',session.id)"
                @keydown.space.prevent="emit('select-session',session.id)"
            >
              <span class="sidebar-session-accent" aria-label="true"></span>
              <span class="sidebar-session-main">
                <span class="sidebar-session-title">{{session.title || '未命名会话'}}</span>
                <span class="sidebar-session-meta">
                  <span class="sidebar-session-status-dot" aria-label="true"></span>
                  <span>{{statusLabel(session.status)}}</span>
                  <span>.</span>
                  <span>{{formatUpdatedAt(session.updated_at)}}</span>
                </span>
                <button
                    class="sidebar-session-delete"
                    type="button"
                    aria-label="删除会话"
                    @click.stop="emit('remove-session',session.id)"
                >
                  <Trash2 :size="13"/>
                </button>
              </span>
            </div>
          </div>
        </div>
      </template>
    </section>
  </aside>
</template>

<style scoped>

</style>
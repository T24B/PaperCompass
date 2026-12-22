<script setup lang="ts">
import {LoaderCircle,Plus,AlertCircle} from "lucide-vue-next";
import AppSidebar from "@/components/AppSidebar.vue";
import {onMounted, ref, watch} from "vue";
import type {SessionSummary} from "@/types/sessions.ts";
import {useRoute, useRouter} from "vue-router";
import {pushToast} from "@/stores/notification.ts";
import ToastStack from "@/components/ToastStack.vue";
import {createSession, deleteSession, listSessions} from "@/api/sessions.ts";

const route=useRoute()  //当前路由实例
const router=useRouter()  //路由器实例

const sidebarCollapsed=ref(localStorage.getItem("pc.sidebar.collapsed")==="1")
const sessions=ref<SessionSummary[]>([])
const creatingSession=ref(false)
const sessionsLoading=ref(false)
const selectedSessionKey=ref("")
const deletingSession=ref(false)
const pendingRemovalSession=ref<SessionSummary | null>(null)

watch(sidebarCollapsed,(value)=>{
  localStorage.setItem("pc.sidebar.collapsed",value?"1":"0")
})

onMounted(async ()=>{
  await refreshSessions()
})

async function refreshSessions(){
  sessionsLoading.value=true
  try{
    const payload=await listSessions()
    sessions.value = payload.sessions
  }catch(error){
    handleError(error,"加载历史会话失败")
  }finally{
    sessionsLoading.value=false
  }
}

async function createNewSession(){
  if(creatingSession.value){
    return
  }
  creatingSession.value=true
  try{
    const payload = await createSession();
    sessions.value=[payload['session'],...sessions.value.filter((session)=>session.id!==payload.session.id)]
    selectedSessionKey.value=payload.session.id
    await ensureSessionsRoute()
  }catch(error){
    handleError(error,"创建会话失败")
  }finally {
    creatingSession.value=false
  }
}

async function selectSession(sessionKey:string){
  if(!sessionKey){
    selectedSessionKey.value=""
    return
  }
  selectedSessionKey.value=sessionKey
  await ensureSessionsRoute()
}

function requestSessionRemoval(sessionKey:string){
  if(deletingSession.value){
    return
  }
  pendingRemovalSession.value=sessions.value.find((session)=>session.id===sessionKey) ?? null
}
function cancelSessionRemoval(){
  if(!deletingSession.value){
    pendingRemovalSession.value=null
  }
}
async function confirmSessionRemoval(){
  const session=pendingRemovalSession.value
  if(!session || deletingSession.value){
    return
  }
  const sessionKey=session.id
  const removeIndex=sessions.value.findIndex((session)=>session.id===sessionKey)
  const wasSelected= selectedSessionKey.value === sessionKey
  deletingSession.value=true
  try{
    await deleteSession(session.id)
    const nextSessions=sessions.value.filter((session)=>session.id!==sessionKey)
    sessions.value=nextSessions
    if(wasSelected){
      const fallback=nextSessions[removeIndex] ?? nextSessions[removeIndex-1]
      selectedSessionKey.value=fallback?.id ?? ""
    }
    pushToast({
      tone:"success",
      title:"会话已删除",
      description:"左侧历史记录已同步更新"
    })
    pendingRemovalSession.value=null
  }catch(error){
    handleError(error,"删除会话失败")
  }finally{
    deletingSession.value=false
  }
}
//历史会话在任何页面都能点；如果当前在设置页，就先跳回会话页
async function ensureSessionsRoute(){
  if(route.name==="sessions"){
    await router.push({name:"sessions"})
  }
}

function handleError(error:unknown,title:string){
  const description=error instanceof Error ? error.message : '未知错误'
  pushToast({
    title,
    description,
    tone:"error"
  })
}
</script>

<template>
  <div class="app-shell" :data-collapsed="sidebarCollapsed">
    <AppSidebar
        :collapsed="sidebarCollapsed"
        :sessions="sessions"
        :loadingSessions="sessionsLoading"
        :creatingSession="creatingSession"
        :selectedKey="selectedSessionKey"
        @toggle="sidebarCollapsed=!sidebarCollapsed"
        @create-session="createNewSession"
        @select-session="selectSession"
        @remove-session="requestSessionRemoval"
    />
    <main class="app-main">

      <header class="mobile-appbar">
        <RouterLink to="/sessions" class="mobile-appbar-brand" aria-label="Paper Compass 会话工作台">
          <span>PC</span>
          <strong>Paper Compass</strong>
        </RouterLink>
        <div class="mobile-appbar-actions">
          <select
              class="mobile-session-picker"
              aria-label="切换研究会话"
          >
            <option value="">新建研究</option>
            <option v-for="session in sessions" :key="session.id" :value="session.id">
              {{session.title || '未命名会话'}}
            </option>
          </select>
          <button
              class="mobile-icon-button"
              aria-label="新建研究"
          >
            <LoaderCircle class="spinning" :size="16"/>
            <Plus :size="17"/>
          </button>
          <RouterLink to="/settings" class="mobile-icon-button" aria-label="系统设置">
            <Plus :size="17"/>
          </RouterLink>
        </div>
      </header>

      <RouterView v-slot="{Component}">
        <component
            :is="Component"
        />
      </RouterView>
    </main>

    <ToastStack/>

    <Teleport to="body">
      <div v-if="pendingRemovalSession" class="session-delete-dialog-backdrop" @click.self="cancelSessionRemoval">
        <section
            class="session-delete-dialog"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="session-delete-dialog-title"
            aria-describedby="session-delete-dialog-description"
        >

          <div class="session-delete-dialog-copy">
            <span class="session-delete-dialog-icon" aria-hidden="true"><AlertCircle :size="20"/></span>
            <div>
              <h2 id="session-delete-dialog-title">确定删除对话？</h2>
              <p id="session-delete-dialog-description">删除后，聊天记录将不可恢复。</p>
            </div>
          </div>

          <div class="session-delete-dialog-actions">
            <button class="session-delete-dialog-cancel" type="button" :disabled="deletingSession" @click="cancelSessionRemoval">取消</button>
            <button class="session-delete-dialog-confirm" type="button" :disabled="deletingSession" @click="confirmSessionRemoval">
              <LoaderCircle v-if="deletingSession" class="spinning" :size="16"/>
              <span>{{deletingSession ? "删除中" : "删除"}}</span>
            </button>
          </div>
        </section>
      </div>
    </Teleport>
  </div>
</template>

<template>
  <div class="chat-page">
    <el-card class="chat-card">
      <template #header>
        <div class="chat-header">
          <div class="chat-header__title">
            <el-icon><ChatDotRound /></el-icon>
            <span>{{ currentTitle }}</span>
          </div>
          <div class="chat-header__actions">
            <el-button :icon="Clock" @click="openDrawer">历史记录</el-button>
            <el-button type="primary" :icon="Plus" @click="newConversation">新对话</el-button>
          </div>
        </div>
      </template>

      <div class="chat-body">
        <div ref="messageBox" class="messages" aria-live="polite">
          <div v-if="!messages.length" class="chat-empty">开始和课程助手聊聊吧</div>
          <div
            v-for="(item, index) in messages"
            :key="index"
            class="message-row"
            :class="item.role === 'user' ? 'message-row--right' : 'message-row--left'"
          >
            <el-avatar
              v-if="item.role === 'assistant'"
              :size="32"
              class="message-avatar"
              :src="logoUrl"
            />
            <div
              class="bubble"
              :class="item.role === 'user' ? 'bubble--user' : 'bubble--assistant'"
            >
              <div
                v-if="item.role === 'assistant' && item.status"
                class="bubble__status"
              >
                {{ item.status }}
              </div>
              <div
                v-if="item.role === 'assistant' && item.steps?.length"
                class="bubble__steps"
              >
                <div v-for="(step, i) in item.steps" :key="i">· {{ step }}</div>
              </div>
              <div
                v-if="item.role === 'user' && item.content"
                class="bubble__text"
              >
                {{ item.content }}
              </div>
              <div
                v-else-if="item.content"
                class="bubble__text chat-md"
                v-html="parseMarkdown(item.content)"
              ></div>
            </div>
          </div>
        </div>

        <div class="chat-input">
          <el-input
            v-model="question"
            type="textarea"
            :rows="2"
            aria-label="输入问题"
            placeholder="例如：我明天有什么课？"
            @keydown.enter.exact.prevent="send"
            @keydown.enter.shift.stop
          ></el-input>
          <el-button
            type="primary"
            class="chat-input__send"
            :loading="sending"
            @click="send"
          >
            发送
          </el-button>
        </div>
      </div>
    </el-card>

    <el-drawer
      v-model="drawerVisible"
      title="历史记录"
      direction="rtl"
      size="320px"
    >
      <div class="history-list">
        <div v-if="!conversations.length" class="history-empty">暂无历史会话</div>
        <div
          v-for="conv in conversations"
          :key="conv.id"
          class="history-item"
          :class="{ 'history-item--active': conv.id === currentConversationId }"
          @click="openConversation(conv.id)"
        >
          <div class="history-item__main">
            <div class="history-item__title">{{ conv.title }}</div>
            <div class="history-item__time">{{ formatTime(conv.update_time) }}</div>
          </div>
          <el-button
            type="danger"
            link
            :icon="Delete"
            class="history-item__delete"
            @click.stop="handleDeleteConversation(conv)"
          />
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { nextTick, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ChatDotRound, Clock, Plus, Delete } from '@element-plus/icons-vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import logoUrl from '@/assets/imgs/logo.png'
import {
  streamChat,
  listConversationsApi,
  listMessagesApi,
  deleteConversationApi
} from '@/api/chat'

marked.setOptions({ gfm: true, breaks: true })

const GREETING = {
  role: 'assistant',
  content:
    '你好，我是校园课程助手。你可以查询自己的课表、提问课程资料，也可以让我制定学习计划；确认后说“保存”，我才会写入学习计划。',
  status: '',
  steps: []
}

const toolLabels = {
  get_my_schedules: '查询我的课表',
  search_course_docs: '检索课程资料',
  save_study_plan: '保存学习计划'
}

const question = ref('')
const messages = ref([{ ...GREETING }])
const sending = ref(false)
const messageBox = ref(null)

const conversations = ref([])
const currentConversationId = ref(null)
const drawerVisible = ref(false)

const currentTitle = ref('课程助手')

function parseMarkdown(text) {
  return DOMPurify.sanitize(marked.parse(text || ''), { USE_PROFILES: { html: true } })
}

function formatTime(value) {
  if (!value) return '-'
  const text = String(value).replace('T', ' ')
  return text.length >= 19 ? text.slice(0, 19) : text
}

async function scrollToBottom() {
  await nextTick()
  messageBox.value?.scrollTo({ top: messageBox.value.scrollHeight })
}

function resetToGreeting() {
  currentConversationId.value = null
  currentTitle.value = '课程助手'
  messages.value = [{ ...GREETING }]
}

async function loadConversations() {
  try {
    const res = await listConversationsApi()
    if (res.code === 200) {
      conversations.value = res.data || []
    }
  } catch (error) {
    // 历史记录加载失败不阻断聊天主流程
    ElMessage.error(error.message || '加载历史记录失败')
  }
}

async function openConversation(id) {
  const res = await listMessagesApi(id)
  if (res.code !== 200) return
  const records = res.data || []
  currentConversationId.value = id
  const conv = conversations.value.find((item) => item.id === id)
  currentTitle.value = conv?.title || '课程助手'
  messages.value = records.map((item) => ({
    role: item.role,
    content: item.content,
    status: '',
    steps: []
  }))
  drawerVisible.value = false
  scrollToBottom()
}

function newConversation() {
  resetToGreeting()
  drawerVisible.value = false
}

function openDrawer() {
  loadConversations()
  drawerVisible.value = true
}

function handleDeleteConversation(conv) {
  ElMessageBox.confirm(`确认删除会话「${conv.title}」？`, '确认删除', {
    type: 'warning'
  }).then(async () => {
    const res = await deleteConversationApi(conv.id)
    if (res.code === 200) {
      ElMessage.success('已删除')
      if (currentConversationId.value === conv.id) {
        resetToGreeting()
      }
      await loadConversations()
    }
  })
}

async function send() {
  const text = question.value.trim()
  if (sending.value || !text) return
  messages.value.push({ role: 'user', content: text })
  messages.value.push({ role: 'assistant', content: '', status: '正在连接', steps: [] })
  const reply = messages.value[messages.value.length - 1]
  question.value = ''
  sending.value = true
  scrollToBottom()

  try {
    await streamChat(
      { question: text, conversation_id: currentConversationId.value },
      (event) => {
        const label = toolLabels[event.name] || event.name
        if (event.type === 'status') {
          reply.status = event.message
        } else if (event.type === 'token') {
          reply.content += event.content
          reply.status = ''
        } else if (event.type === 'tool_start') {
          reply.status = `正在${label}`
          reply.steps.push(`开始：${label}`)
        } else if (event.type === 'tool_end') {
          reply.status = `${label}已返回`
          reply.steps.push(`已返回：${label}`)
        } else if (event.type === 'done') {
          reply.content = event.answer
          reply.status = ''
          if (event.trace?.steps?.length) {
            reply.steps = reply.steps.concat(
              event.trace.steps.map((step) => {
                const label = toolLabels[step.name] || step.name
                const kind = step.type === 'tool' ? '工具' : '模型'
                return `${kind} ${label}：${step.duration_ms}ms`
              })
            )
          }
          if (event.conversation_id) {
            currentConversationId.value = event.conversation_id
            loadConversations()
          }
        } else if (event.type === 'error') {
          throw new Error(event.message)
        }
        scrollToBottom()
      }
    )
  } catch (error) {
    reply.status = `未完成：${error.message}`
    question.value = text
    ElMessage.error(error.message)
  } finally {
    sending.value = false
    scrollToBottom()
  }
}

onMounted(async () => {
  await loadConversations()
  if (conversations.value.length) {
    await openConversation(conversations.value[0].id)
  }
})
</script>

<style scoped>
.chat-page {
  height: calc(100vh - 120px);
  min-height: 480px;
}
.chat-card {
  height: 100%;
  display: flex;
  flex-direction: column;
}
.chat-card :deep(.el-card__body) {
  padding: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.chat-header__title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 16px;
  font-weight: bold;
}
.chat-header__actions {
  display: flex;
  gap: 8px;
}
.chat-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  background-color: #f7f8fa;
}
.chat-empty {
  margin-top: 40px;
  text-align: center;
  color: #c0c4cc;
}
.message-row {
  display: flex;
  align-items: flex-start;
  margin-bottom: 14px;
}
.message-row--right {
  justify-content: flex-end;
}
.message-row--left {
  justify-content: flex-start;
}
.message-avatar {
  flex-shrink: 0;
  margin-right: 8px;
}
.bubble {
  max-width: 70%;
  padding: 10px 14px;
  border-radius: 8px;
  line-height: 1.6;
  word-break: break-word;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
}
.bubble--user {
  background-color: #409eff;
  color: #fff;
}
.bubble--assistant {
  background-color: #fff;
  color: #333;
}
.bubble__status {
  margin-bottom: 6px;
  font-size: 12px;
  color: #909399;
}
.bubble__steps {
  margin-bottom: 8px;
  font-size: 12px;
  color: #909399;
  line-height: 1.5;
}
.bubble__text {
  white-space: pre-wrap;
  word-break: break-word;
}
.chat-input {
  display: flex;
  gap: 8px;
  align-items: flex-end;
  padding: 12px 16px;
  border-top: 1px solid #eee;
  background-color: #fff;
}
.chat-input__send {
  height: 54px;
  width: 90px;
}
.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.history-empty {
  text-align: center;
  color: #c0c4cc;
  padding: 40px 0;
}
.history-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 6px;
  cursor: pointer;
  transition: background-color 0.2s;
}
.history-item:hover {
  background-color: #f5f7fa;
}
.history-item--active {
  background-color: #ecf5ff;
}
.history-item__main {
  flex: 1;
  min-width: 0;
}
.history-item__title {
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.history-item__time {
  margin-top: 4px;
  font-size: 12px;
  color: #909399;
}
.history-item__delete {
  flex-shrink: 0;
}

.chat-md :deep(table) {
  border-collapse: collapse;
  width: 100%;
  margin: 8px 0;
  font-size: 13px;
  display: table;
}
.chat-md :deep(thead),
.chat-md :deep(tbody) {
  display: table-row-group;
}
.chat-md :deep(tr) {
  display: table-row;
}
.chat-md :deep(th),
.chat-md :deep(td) {
  display: table-cell;
  border: 1px solid #dcdfe6;
  padding: 6px 10px;
  text-align: left;
  vertical-align: top;
  word-break: break-word;
}
.chat-md :deep(th) {
  background: #f5f7fa;
  font-weight: 600;
}
.chat-md :deep(p) {
  margin: 0.4em 0;
}
.chat-md :deep(p:first-child) {
  margin-top: 0;
}
.chat-md :deep(p:last-child) {
  margin-bottom: 0;
}
.chat-md :deep(ul),
.chat-md :deep(ol) {
  margin: 0.4em 0;
  padding-left: 1.4em;
}
</style>

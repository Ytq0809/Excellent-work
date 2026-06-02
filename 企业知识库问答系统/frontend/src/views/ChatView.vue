<script setup lang="ts">
import { ref, onMounted, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useChatStore } from '../stores'
import { knowledgeApi } from '../api'
import { marked } from 'marked'

const route = useRoute()
const router = useRouter()
const chatStore = useChatStore()

const inputText = ref('')
const messagesEnd = ref<HTMLElement | null>(null)
const selectedKb = ref<number>()
const kbOptions = ref<any[]>([])
const drawerVisible = ref(false)

onMounted(async () => {
  // 加载会话列表
  chatStore.loadSessions()

  // 加载知识库列表
  try {
    const res = await knowledgeApi.getBases()
    kbOptions.value = res.data
  } catch {}

  // 如果有 sessionId 路由参数
  if (route.params.sessionId) {
    chatStore.loadMessages(route.params.sessionId as string)
  }
})

// 监听新消息，自动滚动到底部
watch(
  () => chatStore.messages.length,
  () => {
    nextTick(() => {
      messagesEnd.value?.scrollIntoView({ behavior: 'smooth' })
    })
  }
)

async function send() {
  const msg = inputText.value.trim()
  if (!msg || chatStore.loading) return

  inputText.value = ''
  await chatStore.sendMessage(msg, selectedKb.value)

  // 更新 URL
  if (chatStore.currentSessionId) {
    router.replace(`/chat/${chatStore.currentSessionId}`)
  }
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    send()
  }
}

function selectSession(sessionId: string) {
  router.push(`/chat/${sessionId}`)
  chatStore.loadMessages(sessionId)
}

function newChat() {
  chatStore.clearMessages()
  router.push('/chat')
}

function renderMarkdown(text: string): string {
  return marked(text) as string
}
</script>

<template>
  <div class="chat-layout">
    <!-- 侧边栏 -->
    <el-drawer
      v-model="drawerVisible"
      title="会话历史"
      size="300px"
      :with-header="true"
    >
      <div class="session-list">
        <el-button type="primary" class="new-chat-btn" @click="newChat">
          <el-icon><Plus /></el-icon> 新对话
        </el-button>
        <div
          v-for="s in chatStore.sessions"
          :key="s.session_id"
          class="session-item"
          :class="{ active: s.session_id === chatStore.currentSessionId }"
          @click="selectSession(s.session_id)"
        >
          <el-icon><ChatDotRound /></el-icon>
          <span class="session-title">{{ s.title }}</span>
        </div>
        <el-empty v-if="chatStore.sessions.length === 0" description="暂无会话" />
      </div>
    </el-drawer>

    <div class="chat-main">
      <!-- 顶部栏 -->
      <div class="chat-header">
        <el-button @click="drawerVisible = true" text>
          <el-icon><Operation /></el-icon>
        </el-button>
        <h2>智能知识库问答</h2>
        <el-select
          v-model="selectedKb"
          placeholder="选择知识库 (可选)"
          clearable
          size="small"
          style="width: 200px"
        >
          <el-option
            v-for="kb in kbOptions"
            :key="kb.id"
            :label="kb.name"
            :value="kb.id"
          />
        </el-select>
      </div>

      <!-- 消息区域 -->
      <div class="messages-area">
        <div v-if="chatStore.messages.length === 0" class="welcome">
          <el-icon :size="48"><ChatLineSquare /></el-icon>
          <h3>欢迎使用企业智能知识库问答系统</h3>
          <p>您可以上传文档到知识库，然后向我提问相关内容</p>
        </div>

        <div
          v-for="(msg, idx) in chatStore.messages"
          :key="idx"
          class="message-item"
          :class="msg.role"
        >
          <div class="avatar">
            <el-avatar :size="36" :icon="msg.role === 'user' ? 'UserFilled' : 'Promotion'" />
          </div>
          <div class="bubble">
            <div class="msg-content" v-html="renderMarkdown(msg.content)"></div>
            <!-- 来源 -->
            <div v-if="msg.sources && msg.sources.length" class="sources">
              <el-tag size="small" type="info" v-for="(s, si) in msg.sources" :key="si">
                来源 {{ Number(si) + 1 }} ({{ Number(s.score).toFixed(2) }})
              </el-tag>
            </div>
            <div class="msg-time">{{ new Date(msg.created_at).toLocaleTimeString() }}</div>
          </div>
        </div>

        <!-- 加载动画 -->
        <div v-if="chatStore.loading" class="loading-indicator">
          <div class="typing-dots">
            <span></span><span></span><span></span>
          </div>
        </div>

        <div ref="messagesEnd"></div>
      </div>

      <!-- 输入区域 -->
      <div class="input-area">
        <el-input
          v-model="inputText"
          type="textarea"
          :rows="2"
          :disabled="chatStore.loading"
          placeholder="输入您的问题... (Enter 发送, Shift+Enter 换行)"
          @keydown="handleKeydown"
        />
        <el-button
          type="primary"
          :loading="chatStore.loading"
          @click="send"
          class="send-btn"
        >
          <el-icon><Promotion /></el-icon>
          发送
        </el-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-layout {
  display: flex;
  height: 100vh;
  background: #f5f7fa;
}

.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  max-width: 900px;
  margin: 0 auto;
  width: 100%;
}

.chat-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 24px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
}

.chat-header h2 {
  flex: 1;
  margin: 0;
  font-size: 18px;
  color: #303133;
}

.messages-area {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

.welcome {
  text-align: center;
  padding: 80px 20px;
  color: #909399;
}

.welcome h3 {
  margin: 16px 0 8px;
  color: #303133;
}

.message-item {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.message-item.assistant {
  flex-direction: row;
}

.message-item.user {
  flex-direction: row-reverse;
}

.avatar {
  flex-shrink: 0;
}

.bubble {
  max-width: 70%;
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  font-size: 14px;
}

.message-item.assistant .bubble {
  background: #fff;
  border: 1px solid #e4e7ed;
}

.message-item.user .bubble {
  background: #409eff;
  color: #fff;
}

.msg-content :deep(p) {
  margin: 4px 0;
}

.msg-content :deep(code) {
  background: #f0f2f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
}

.msg-content :deep(pre) {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 12px;
  border-radius: 8px;
  overflow-x: auto;
}

.sources {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 8px;
}

.msg-time {
  font-size: 11px;
  color: #c0c4cc;
  margin-top: 4px;
}

.message-item.user .msg-time {
  color: rgba(255,255,255,0.7);
  text-align: right;
}

.loading-indicator {
  padding: 12px 48px;
}

.typing-dots {
  display: flex;
  gap: 4px;
  padding: 8px 12px;
  background: #fff;
  border-radius: 12px;
  border: 1px solid #e4e7ed;
  width: fit-content;
}

.typing-dots span {
  width: 8px;
  height: 8px;
  background: #409eff;
  border-radius: 50%;
  animation: bounce 1.4s infinite;
}

.typing-dots span:nth-child(2) { animation-delay: 0.2s; }
.typing-dots span:nth-child(3) { animation-delay: 0.4s; }

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0.6); opacity: 0.4; }
  40% { transform: scale(1); opacity: 1; }
}

.input-area {
  display: flex;
  gap: 12px;
  padding: 16px 24px;
  background: #fff;
  border-top: 1px solid #e4e7ed;
  align-items: flex-end;
}

.input-area :deep(.el-textarea) {
  flex: 1;
}

.send-btn {
  height: 60px;
  width: 90px;
}

/* 侧边栏 */
.session-list {
  padding: 0 8px;
}

.new-chat-btn {
  width: 100%;
  margin-bottom: 12px;
}

.session-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
}

.session-item:hover {
  background: #f0f2f5;
}

.session-item.active {
  background: #ecf5ff;
  color: #409eff;
}

.session-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 14px;
}

.session-item .el-icon {
  flex-shrink: 0;
}
</style>

<template>
  <div class="bailian-chat fa-full-height">
    <ElContainer class="chat-layout">
      <ElAside width="260px" class="agent-sidebar">
        <div class="sidebar-header">
          <span class="title">智能体</span>
        </div>
        <div v-loading="agentsLoading" class="agent-list">
          <div
            v-for="agent in agents"
            :key="agent.id"
            class="agent-item"
            :class="{ active: currentAgent?.id === agent.id }"
            @click="selectAgent(agent)"
          >
            <div class="agent-avatar">{{ agent.name?.charAt(0) || "A" }}</div>
            <div class="agent-info">
              <div class="agent-name">{{ agent.name }}</div>
              <div class="agent-desc">{{ agent.description || "暂无描述" }}</div>
            </div>
          </div>
          <ElEmpty v-if="!agentsLoading && agents.length === 0" description="请先在应用配置中添加智能体" />
        </div>
      </ElAside>

      <ElContainer class="chat-main">
        <ElHeader height="56px" class="chat-header">
          <span class="current-agent">{{ currentAgent?.name || "请选择智能体" }}</span>
          <ElButton v-if="messages.length" text type="danger" @click="clearChat">清空对话</ElButton>
        </ElHeader>

        <ElMain ref="messageContainerRef" class="message-area">
          <div v-if="!currentAgent" class="empty-tip">
            <ElEmpty description="从左侧选择一个智能体开始对话" />
          </div>
          <template v-else>
            <div v-if="messages.length === 0" class="welcome-tip">
              <p>你好，我是 {{ currentAgent.name }}</p>
              <p class="sub">{{ currentAgent.description || "有什么可以帮你的？" }}</p>
            </div>
            <div
              v-for="(msg, index) in messages"
              :key="index"
              class="message-row"
              :class="msg.role"
            >
              <div class="bubble">
                <div class="bubble-content">{{ msg.content }}</div>
                <div v-if="msg.loading" class="typing">
                  <span /><span /><span />
                </div>
              </div>
            </div>
          </template>
        </ElMain>

        <ElFooter height="auto" class="input-area">
          <div v-if="currentAgent?.biz_param_fields?.length" class="biz-params-panel">
            <div class="biz-params-title">
              本次调用的业务参数（已按应用配置中的「测试占位」预填，可改；对外接口仍须在 biz_params 中传值）
            </div>
            <div class="biz-params-grid">
              <div
                v-for="field in currentAgent.biz_param_fields"
                :key="field.key"
                class="biz-param-item"
              >
                <label>{{ field.label || field.key }}</label>
                <ElSwitch
                  v-if="field.type === 'boolean'"
                  v-model="runtimeBizValues[field.key]"
                />
                <ElInput
                  v-else
                  v-model="runtimeBizValues[field.key]"
                  :placeholder="field.key"
                  clearable
                />
              </div>
            </div>
          </div>
          <div class="input-box">
            <ElInput
              v-model="inputText"
              type="textarea"
              :rows="3"
              resize="none"
              placeholder="输入消息，Enter 发送，Shift+Enter 换行"
              :disabled="!currentAgent || sending"
              @keydown.enter="onEnterKey"
            />
            <ElButton
              v-if="sending"
              type="danger"
              plain
              @click="cancelStream"
            >
              停止
            </ElButton>
            <ElButton
              v-else
              type="primary"
              :disabled="!currentAgent || !inputText.trim()"
              @click="sendMessage"
            >
              发送
            </ElButton>
          </div>
        </ElFooter>
      </ElContainer>
    </ElContainer>
  </div>
</template>

<script setup lang="ts">
defineOptions({ name: "BailianChat", inheritAttrs: false });

import { nextTick, onActivated, onBeforeUnmount, onMounted, reactive, ref, watch } from "vue";
import type { BailianBizField } from "@/api/module_bailian/app";
import { ElMessage } from "element-plus";
import BailianAppAPI, { type BailianAppSimple } from "@/api/module_bailian/app";
import BailianChatAPI, { type BailianChatStreamEvent } from "@/api/module_bailian/chat";
import { Auth } from "@/utils/auth";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  loading?: boolean;
}

const agents = ref<BailianAppSimple[]>([]);
const agentsLoading = ref(false);
const currentAgent = ref<BailianAppSimple | null>(null);
const messages = ref<ChatMessage[]>([]);
const inputText = ref("");
const sending = ref(false);
const sessionId = ref<string | undefined>();
const runtimeBizValues = reactive<Record<string, string | boolean>>({});
const messageContainerRef = ref();
let streamController: AbortController | null = null;
let abortByUser = false;

function initialBizValue(f: BailianBizField): string | boolean {
  if (f.type === "boolean") {
    const ph = f.test_placeholder?.trim().toLowerCase();
    if (ph === "true" || ph === "1") return true;
    if (ph === "false" || ph === "0") return false;
    return false;
  }
  return f.test_placeholder?.trim() ?? "";
}

function resetRuntimeBizParams(fields?: BailianBizField[]) {
  Object.keys(runtimeBizValues).forEach((k) => delete runtimeBizValues[k]);
  for (const f of fields || []) {
    runtimeBizValues[f.key] = initialBizValue(f);
  }
}

function buildChatParameters(): Record<string, unknown> | undefined {
  const fields = currentAgent.value?.biz_param_fields || [];
  if (!fields.length) return undefined;
  const out: Record<string, unknown> = {};
  for (const f of fields) {
    const raw = runtimeBizValues[f.key];
    if (raw === undefined || raw === "" || raw === null) continue;
    if (f.type === "number") {
      const n = Number(raw);
      if (!Number.isNaN(n)) out[f.key] = n;
    } else if (f.type === "boolean") {
      out[f.key] = Boolean(raw);
    } else if (f.type === "json") {
      try {
        out[f.key] = JSON.parse(String(raw));
      } catch {
        throw new Error(`${f.key} 不是合法 JSON`);
      }
    } else {
      out[f.key] = raw;
    }
  }
  return Object.keys(out).length ? out : undefined;
}

watch(
  () => currentAgent.value?.id,
  () => resetRuntimeBizParams(currentAgent.value?.biz_param_fields),
  { immediate: true }
);

const scrollToBottom = async () => {
  await nextTick();
  const el = messageContainerRef.value?.$el as HTMLElement | undefined;
  if (el) el.scrollTop = el.scrollHeight;
};

const loadAgents = async () => {
  agentsLoading.value = true;
  try {
    const { data } = await BailianAppAPI.getAvailableApps();
    const list = data.data || [];
    agents.value = list;
    if (!list.length) {
      currentAgent.value = null;
      return;
    }
    const prevId = currentAgent.value?.id;
    const stillThere = prevId ? list.find((a) => a.id === prevId) : undefined;
    if (stillThere) {
      currentAgent.value = stillThere;
    } else {
      if (prevId) {
        messages.value = [];
        sessionId.value = undefined;
      }
      currentAgent.value = list[0];
    }
  } finally {
    agentsLoading.value = false;
  }
};

const selectAgent = (agent: BailianAppSimple) => {
  if (currentAgent.value?.id === agent.id) return;
  currentAgent.value = agent;
  messages.value = [];
  sessionId.value = undefined;
};

const clearChat = () => {
  cancelStream(false);
  messages.value = [];
  sessionId.value = undefined;
};

const cancelStream = (showMessage = true) => {
  abortByUser = true;
  streamController?.abort();
  streamController = null;
  sending.value = false;
  const last = messages.value[messages.value.length - 1];
  if (last?.loading) {
    last.loading = false;
    if (!last.content) last.content = "已停止生成";
  }
  if (showMessage) ElMessage.info("已停止生成");
};

const onEnterKey = (e: KeyboardEvent) => {
  if (!e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
};

const updateLastAssistant = (updater: (message: ChatMessage) => void) => {
  const last = messages.value[messages.value.length - 1];
  if (last?.role === "assistant") updater(last);
};

const fallbackAsk = async (text: string, parameters?: Record<string, unknown>) => {
  const { data } = await BailianChatAPI.ask({
    app_config_id: currentAgent.value!.id,
    question: text,
    session_id: sessionId.value,
    parameters,
  }, 120000);
  const result = data.data;
  sessionId.value = result.session_id;
  updateLastAssistant((message) => {
    message.content = result.answer;
    message.loading = false;
  });
};

const handleStreamEvent = async (event: BailianChatStreamEvent) => {
  if (event.event === "start" && event.session_id) {
    sessionId.value = event.session_id;
    return;
  }
  if (event.event === "delta" && event.answer) {
    updateLastAssistant((message) => {
      message.content += event.answer;
      message.loading = false;
    });
    await scrollToBottom();
    return;
  }
  if (event.event === "done") {
    sessionId.value = event.session_id || sessionId.value;
    updateLastAssistant((message) => {
      if (!message.content && event.answer) message.content = event.answer;
      message.loading = false;
    });
    return;
  }
  if (event.event === "error") {
    throw new Error(event.message || "流式请求失败");
  }
};

const readStream = async (text: string) => {
  abortByUser = false;
  streamController = new AbortController();
  const response = await fetch(BailianChatAPI.streamUrl(), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${Auth.getAccessToken()}`,
    },
    body: JSON.stringify({
      app_config_id: currentAgent.value!.id,
      question: text,
      session_id: sessionId.value,
    }),
    signal: streamController.signal,
  });
  if (!response.ok || !response.body) {
    throw new Error("流式请求不可用");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() || "";
    for (const chunk of chunks) {
      const dataLine = chunk.split("\n").find((line) => line.startsWith("data:"));
      if (!dataLine) continue;
      await handleStreamEvent(JSON.parse(dataLine.slice(5).trim()));
    }
  }
};

const sendMessage = async () => {
  const text = inputText.value.trim();
  if (!text || !currentAgent.value || sending.value) return;

  messages.value.push({ role: "user", content: text });
  messages.value.push({ role: "assistant", content: "", loading: true });
  inputText.value = "";
  sending.value = true;
  await scrollToBottom();

  try {
    const parameters = buildChatParameters();
    await fallbackAsk(text, parameters);
  } catch (error) {
    updateLastAssistant((message) => {
      message.content = "请求失败，请稍后重试";
      message.loading = false;
    });
    ElMessage.error(error instanceof Error ? error.message : "发送失败");
  } finally {
    sending.value = false;
    streamController = null;
    await scrollToBottom();
  }
};

onMounted(loadAgents);
onActivated(loadAgents);
onBeforeUnmount(() => cancelStream(false));
</script>

<style scoped lang="scss">
.bailian-chat {
  background: var(--el-bg-color);
}

.chat-layout {
  height: 100%;
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  overflow: hidden;
}

.agent-sidebar {
  border-right: 1px solid var(--el-border-color-light);
  background: var(--el-fill-color-blank);
  display: flex;
  flex-direction: column;
}

.sidebar-header {
  padding: 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  .title {
    font-weight: 600;
    font-size: 15px;
  }
}

.agent-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.agent-item {
  display: flex;
  gap: 10px;
  padding: 10px;
  border-radius: 8px;
  cursor: pointer;
  margin-bottom: 4px;
  transition: background 0.2s;

  &:hover,
  &.active {
    background: var(--el-color-primary-light-9);
  }

  &.active .agent-name {
    color: var(--el-color-primary);
  }
}

.agent-avatar {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  background: var(--el-color-primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  flex-shrink: 0;
}

.agent-info {
  min-width: 0;
}

.agent-name {
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.agent-desc {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-top: 2px;
}

.chat-main {
  display: flex;
  flex-direction: column;
  background: #ededed;
}

.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--el-fill-color-blank);
  border-bottom: 1px solid var(--el-border-color-lighter);
  padding: 0 20px;

  .current-agent {
    font-weight: 600;
  }
}

.message-area {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.empty-tip,
.welcome-tip {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--el-text-color-secondary);

  .sub {
    font-size: 13px;
    margin-top: 8px;
  }
}

.message-row {
  display: flex;
  margin-bottom: 16px;

  &.user {
    justify-content: flex-end;
    .bubble {
      background: #95ec69;
      border-radius: 8px 2px 8px 8px;
    }
  }

  &.assistant {
    justify-content: flex-start;
    .bubble {
      background: #fff;
      border-radius: 2px 8px 8px 8px;
    }
  }
}

.bubble {
  max-width: 70%;
  padding: 10px 14px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
  line-height: 1.6;
  word-break: break-word;
  white-space: pre-wrap;
}

.typing {
  display: inline-flex;
  gap: 4px;
  margin-left: 4px;

  span {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--el-text-color-secondary);
    animation: blink 1.2s infinite;

    &:nth-child(2) { animation-delay: 0.2s; }
    &:nth-child(3) { animation-delay: 0.4s; }
  }
}

@keyframes blink {
  0%, 80%, 100% { opacity: 0.3; }
  40% { opacity: 1; }
}

.biz-params-panel {
  margin-bottom: 12px;
  padding: 10px 12px;
  background: var(--el-fill-color-light);
  border-radius: 8px;
}

.biz-params-title {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 8px;
}

.biz-params-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 8px 12px;
}

.biz-param-item {
  display: flex;
  flex-direction: column;
  gap: 4px;

  label {
    font-size: 12px;
    color: var(--el-text-color-regular);
  }
}

.input-area {
  background: var(--el-fill-color-blank);
  border-top: 1px solid var(--el-border-color-lighter);
  padding: 12px 16px;
}

.input-box {
  display: flex;
  gap: 12px;
  align-items: flex-end;

  .el-textarea {
    flex: 1;
  }
}
</style>

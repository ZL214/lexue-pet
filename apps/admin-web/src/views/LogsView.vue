<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import { formatDateTime, request, toQuery } from '@/api/client'
import type {
  AiCallLogItem,
  AuditLogItem,
  PageData,
  TutoringDetail,
} from '@/api/types'

const activeTab = ref('ai')

const aiLoading = ref(false)
const aiRows = ref<AiCallLogItem[]>([])
const aiPage = ref(1)
const aiPageSize = ref(20)
const aiTotal = ref(0)
const aiFilters = reactive({
  call_type: undefined as string | undefined,
  status: undefined as string | undefined,
})

const auditLoading = ref(false)
const auditRows = ref<AuditLogItem[]>([])
const auditPage = ref(1)
const auditPageSize = ref(20)
const auditTotal = ref(0)
const auditFilters = reactive({
  actor_type: undefined as string | undefined,
  action_type: '',
  outcome: undefined as string | undefined,
})
const auditDetail = reactive({ open: false, data: '' })

const tutoringLoading = ref(false)
const sessionId = ref('')
const tutoring = ref<TutoringDetail | null>(null)

const callTypeOptions = [
  { value: 'vlm', label: 'VLM' },
  { value: 'ocr', label: 'OCR' },
  { value: 'asr', label: 'ASR' },
  { value: 'tts', label: 'TTS' },
  { value: 'llm', label: 'LLM' },
  { value: 'embedding', label: 'Embedding' },
]
const callStatusOptions = [
  { value: 'success', label: '成功' },
  { value: 'degraded', label: '降级' },
  { value: 'failed', label: '失败' },
]
const actorOptions = [
  { value: 'parent', label: '家长' },
  { value: 'child', label: '学生' },
  { value: 'admin', label: '管理员' },
  { value: 'system', label: '系统' },
]
const outcomeOptions = [
  { value: 'success', label: '成功' },
  { value: 'denied', label: '拒绝' },
  { value: 'failed', label: '失败' },
]

const aiColumns = [
  { title: 'ID', dataIndex: 'id', width: 70 },
  { title: '类型', dataIndex: 'call_type', width: 90 },
  { title: '提供方', dataIndex: 'provider', width: 110 },
  { title: '模型', dataIndex: 'model', width: 160 },
  { title: '状态', dataIndex: 'status', width: 90 },
  { title: '耗时', dataIndex: 'latency_ms', width: 80 },
  { title: '孩子', dataIndex: 'child_id', width: 70 },
  { title: '时间', dataIndex: 'created_at', width: 170 },
]

const auditColumns = [
  { title: 'ID', dataIndex: 'id', width: 70 },
  { title: '操作者', dataIndex: 'actor_type', width: 90 },
  { title: '动作', dataIndex: 'action_type', width: 180 },
  { title: '对象', dataIndex: 'target_type', width: 150 },
  { title: '结果', dataIndex: 'outcome', width: 80 },
  { title: '详情', dataIndex: 'detail', ellipsis: true },
  { title: '时间', dataIndex: 'created_at', width: 170 },
  { title: '操作', dataIndex: 'actions', width: 80 },
]

async function loadAiLogs() {
  aiLoading.value = true
  try {
    const data = await request<PageData<AiCallLogItem>>(
      '/admin/ai-call-logs' +
        toQuery({
          call_type: aiFilters.call_type,
          status: aiFilters.status,
          page: aiPage.value,
          page_size: aiPageSize.value,
        }),
    )
    aiRows.value = data.items
    aiTotal.value = data.total
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载 AI 日志失败')
  } finally {
    aiLoading.value = false
  }
}

async function loadAuditLogs() {
  auditLoading.value = true
  try {
    const data = await request<PageData<AuditLogItem>>(
      '/admin/audit-logs' +
        toQuery({
          actor_type: auditFilters.actor_type,
          action_type: auditFilters.action_type.trim() || undefined,
          outcome: auditFilters.outcome,
          page: auditPage.value,
          page_size: auditPageSize.value,
        }),
    )
    auditRows.value = data.items
    auditTotal.value = data.total
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载审计日志失败')
  } finally {
    auditLoading.value = false
  }
}

async function loadTutoring() {
  if (!sessionId.value.trim()) {
    message.warning('请输入辅导会话 ID')
    return
  }
  tutoringLoading.value = true
  try {
    tutoring.value = await request<TutoringDetail>(
      `/admin/tutoring-sessions/${sessionId.value.trim()}`,
    )
  } catch (error) {
    tutoring.value = null
    message.error(error instanceof Error ? error.message : '加载辅导会话失败')
  } finally {
    tutoringLoading.value = false
  }
}

function openAuditDetail(row: AuditLogItem) {
  auditDetail.open = true
  auditDetail.data = JSON.stringify(row.detail, null, 2)
}

function onAiChange(pagination: { current?: number }) {
  aiPage.value = pagination.current || 1
  loadAiLogs()
}

function onAuditChange(pagination: { current?: number }) {
  auditPage.value = pagination.current || 1
  loadAuditLogs()
}

onMounted(async () => {
  await Promise.all([loadAiLogs(), loadAuditLogs()])
})
</script>

<template>
  <div class="page-card">
    <div class="page-head">
      <div>
        <h2 class="page-title">运行日志</h2>
        <div class="page-desc">AI 调用与降级、后台审计、辅导会话完整文本（不含音频与原图）。</div>
      </div>
    </div>

    <a-tabs v-model:activeKey="activeTab">
      <a-tab-pane key="ai" tab="AI 调用">
        <div class="filter-row">
          <a-select
            v-model:value="aiFilters.call_type"
            :options="callTypeOptions"
            allow-clear
            placeholder="能力类型"
            style="width: 130px"
            @change="loadAiLogs"
          />
          <a-select
            v-model:value="aiFilters.status"
            :options="callStatusOptions"
            allow-clear
            placeholder="状态"
            style="width: 110px"
            @change="loadAiLogs"
          />
          <a-button @click="loadAiLogs">刷新</a-button>
        </div>
        <a-table
          :columns="aiColumns"
          :data-source="aiRows"
          :loading="aiLoading"
          row-key="id"
          size="middle"
          :pagination="{ current: aiPage, pageSize: aiPageSize, total: aiTotal, showSizeChanger: false }"
          @change="onAiChange"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.dataIndex === 'status'">
              <a-tag :color="record.status === 'success' ? 'green' : record.status === 'degraded' ? 'gold' : 'red'">
                {{ callStatusOptions.find((item) => item.value === record.status)?.label || record.status }}
              </a-tag>
            </template>
            <template v-else-if="column.dataIndex === 'latency_ms'">
              {{ record.latency_ms ? `${record.latency_ms} ms` : '—' }}
            </template>
            <template v-else-if="column.dataIndex === 'created_at'">
              {{ formatDateTime(record.created_at) }}
            </template>
          </template>
        </a-table>
      </a-tab-pane>

      <a-tab-pane key="audit" tab="审计日志">
        <div class="filter-row">
          <a-select
            v-model:value="auditFilters.actor_type"
            :options="actorOptions"
            allow-clear
            placeholder="操作者"
            style="width: 120px"
            @change="loadAuditLogs"
          />
          <a-input
            v-model:value="auditFilters.action_type"
            placeholder="动作，例如 question_approved"
            style="width: 220px"
            allow-clear
            @press-enter="loadAuditLogs"
          />
          <a-select
            v-model:value="auditFilters.outcome"
            :options="outcomeOptions"
            allow-clear
            placeholder="结果"
            style="width: 110px"
            @change="loadAuditLogs"
          />
          <a-button type="primary" ghost @click="loadAuditLogs">查询</a-button>
        </div>
        <a-table
          :columns="auditColumns"
          :data-source="auditRows"
          :loading="auditLoading"
          row-key="id"
          size="middle"
          :scroll="{ x: 1000 }"
          :pagination="{ current: auditPage, pageSize: auditPageSize, total: auditTotal, showSizeChanger: false }"
          @change="onAuditChange"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.dataIndex === 'actor_type'">
              {{ actorOptions.find((item) => item.value === record.actor_type)?.label || record.actor_type }}
              <span v-if="record.actor_id" class="muted">#{{ record.actor_id }}</span>
            </template>
            <template v-else-if="column.dataIndex === 'target_type'">
              {{ record.target_type }}
              <span v-if="record.target_id" class="muted">#{{ record.target_id }}</span>
            </template>
            <template v-else-if="column.dataIndex === 'outcome'">
              <a-tag :color="record.outcome === 'success' ? 'green' : record.outcome === 'denied' ? 'gold' : 'red'">
                {{ outcomeOptions.find((item) => item.value === record.outcome)?.label || record.outcome }}
              </a-tag>
            </template>
            <template v-else-if="column.dataIndex === 'detail'">
              <span class="json-cell">{{ record.detail ? JSON.stringify(record.detail) : '—' }}</span>
            </template>
            <template v-else-if="column.dataIndex === 'created_at'">
              {{ formatDateTime(record.created_at) }}
            </template>
            <template v-else-if="column.dataIndex === 'actions'">
              <a-button size="small" @click="openAuditDetail(record)">详情</a-button>
            </template>
          </template>
        </a-table>
      </a-tab-pane>

      <a-tab-pane key="tutoring" tab="辅导会话">
        <div class="filter-row">
          <a-input
            v-model:value="sessionId"
            placeholder="输入辅导会话 ID"
            style="width: 260px"
            @press-enter="loadTutoring"
          />
          <a-button type="primary" :loading="tutoringLoading" @click="loadTutoring">查看</a-button>
        </div>

        <a-empty v-if="!tutoring" description="输入会话 ID 查看完整文本对话（仅管理员）" />
        <template v-else>
          <a-descriptions bordered size="small" :column="2">
            <a-descriptions-item label="会话 ID">{{ tutoring.id }}</a-descriptions-item>
            <a-descriptions-item label="孩子 ID">{{ tutoring.child_id }}</a-descriptions-item>
            <a-descriptions-item label="匹配方式">{{ tutoring.match_type }}</a-descriptions-item>
            <a-descriptions-item label="状态">{{ tutoring.status }}</a-descriptions-item>
            <a-descriptions-item label="开始时间">{{ formatDateTime(tutoring.started_at) }}</a-descriptions-item>
            <a-descriptions-item label="结束时间">{{ formatDateTime(tutoring.ended_at) }}</a-descriptions-item>
            <a-descriptions-item label="确认文本" :span="2">
              {{ tutoring.confirmed_text || '—' }}
            </a-descriptions-item>
          </a-descriptions>
          <div style="margin-top: 16px">
            <div v-for="turn in tutoring.turns" :key="turn.turn_no" class="turn-row">
              <div class="turn-speaker" :class="{ tutor: turn.speaker === 'tutor' }">
                {{ turn.speaker === 'student' ? '学生' : '宠物' }}
              </div>
              <div>
                <div>{{ turn.content_text || turn.transcript_text || '（无文本）' }}</div>
                <div class="muted" style="font-size: 12px; margin-top: 4px">
                  第 {{ turn.turn_no }} 轮
                  <span v-if="turn.step_no"> · 步骤 {{ turn.step_no }}</span>
                  <span v-if="turn.is_degraded"> · 基础解析</span>
                </div>
              </div>
            </div>
          </div>
        </template>
      </a-tab-pane>
    </a-tabs>

    <a-modal v-model:open="auditDetail.open" title="审计详情" :footer="null" width="620px">
      <pre class="json-cell" style="max-height: 60vh; overflow: auto">{{ auditDetail.data || '—' }}</pre>
    </a-modal>
  </div>
</template>

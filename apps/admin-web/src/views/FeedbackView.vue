<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import { formatDateTime, request, toQuery } from '@/api/client'
import type { FeedbackItem, PageData } from '@/api/types'

const loading = ref(false)
const rows = ref<FeedbackItem[]>([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const status = ref<string | undefined>('pending')

const modal = reactive({
  open: false,
  loading: false,
  id: '',
  content: '',
  reply: '',
  processed: false,
})

const statusOptions = [
  { value: 'pending', label: '待处理' },
  { value: 'processed', label: '已处理' },
]

const columns = [
  { title: 'ID', dataIndex: 'id', width: 70 },
  { title: '对象', dataIndex: 'target_type', width: 90 },
  { title: '反馈内容', dataIndex: 'content', ellipsis: true },
  { title: '状态', dataIndex: 'status', width: 90 },
  { title: '孩子', dataIndex: 'child_id', width: 80 },
  { title: '提交时间', dataIndex: 'created_at', width: 170 },
  { title: '处理意见', dataIndex: 'reply_text', ellipsis: true },
  { title: '操作', dataIndex: 'actions', width: 100 },
]

const targetLabels: Record<string, string> = {
  question: '题目',
  tutoring: '辅导',
  other: '其他',
}

async function load() {
  loading.value = true
  try {
    const data = await request<PageData<FeedbackItem>>(
      '/admin/feedback' +
        toQuery({ status: status.value, page: page.value, page_size: pageSize.value }),
    )
    rows.value = data.items
    total.value = data.total
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载反馈失败')
  } finally {
    loading.value = false
  }
}

function openProcess(row: FeedbackItem) {
  modal.open = true
  modal.id = row.id
  modal.content = row.content
  modal.reply = row.reply_text || ''
  modal.processed = row.status === 'processed'
}

async function submitProcess() {
  if (modal.processed) {
    modal.open = false
    return
  }
  if (!modal.reply.trim()) {
    message.warning('请填写处理意见')
    return
  }
  modal.loading = true
  try {
    await request(`/admin/feedback/${modal.id}/process`, {
      method: 'POST',
      body: { reply_text: modal.reply.trim() },
    })
    message.success('反馈已处理')
    modal.open = false
    await load()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '处理失败')
  } finally {
    modal.loading = false
  }
}

function onTableChange(pagination: { current?: number }) {
  page.value = pagination.current || 1
  load()
}

onMounted(load)
</script>

<template>
  <div class="page-card">
    <div class="page-head">
      <div>
        <h2 class="page-title">反馈处理</h2>
        <div class="page-desc">家长对题目、解析或辅导内容提交的疑问；处理意见会回显到家长端。</div>
      </div>
    </div>

    <div class="filter-row">
      <a-select
        v-model:value="status"
        :options="statusOptions"
        allow-clear
        placeholder="状态"
        style="width: 130px"
        @change="load"
      />
      <a-button @click="load">刷新</a-button>
    </div>

    <a-table
      :columns="columns"
      :data-source="rows"
      :loading="loading"
      row-key="id"
      size="middle"
      :scroll="{ x: 1050 }"
      :pagination="{
        current: page,
        pageSize,
        total,
        showSizeChanger: false,
        showTotal: (value: number) => `共 ${value} 条`,
      }"
      @change="onTableChange"
    >
      <template #bodyCell="{ column, record }">
        <template v-if="column.dataIndex === 'target_type'">
          {{ targetLabels[record.target_type] || record.target_type }}
          <span v-if="record.question_id" class="muted">#{{ record.question_id }}</span>
        </template>
        <template v-else-if="column.dataIndex === 'status'">
          <a-tag :color="record.status === 'processed' ? 'green' : 'gold'">
            {{ record.status === 'processed' ? '已处理' : '待处理' }}
          </a-tag>
        </template>
        <template v-else-if="column.dataIndex === 'created_at'">
          {{ formatDateTime(record.created_at) }}
        </template>
        <template v-else-if="column.dataIndex === 'actions'">
          <a-button
            v-if="record.status === 'pending'"
            size="small"
            type="primary"
            @click="openProcess(record)"
          >
            处理
          </a-button>
          <a-button v-else size="small" @click="openProcess(record)">查看</a-button>
        </template>
      </template>
    </a-table>

    <a-modal
      v-model:open="modal.open"
      title="处理反馈"
      :confirm-loading="modal.loading"
      :ok-button-props="{ disabled: modal.processed }"
      @ok="submitProcess"
    >
      <a-form layout="vertical">
        <a-form-item label="反馈内容">
          <a-textarea :value="modal.content" :rows="4" disabled />
        </a-form-item>
        <a-form-item label="处理意见" required>
          <a-textarea
            v-model:value="modal.reply"
            :rows="4"
            maxlength="2000"
            show-count
            placeholder="例如：已调整该题解析，感谢反馈。"
          />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

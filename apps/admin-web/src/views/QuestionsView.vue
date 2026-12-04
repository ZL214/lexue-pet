<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import { formatDateTime, request, toQuery } from '@/api/client'
import type { AdminQuestion, KnowledgePoint, PageData } from '@/api/types'

const loading = ref(false)
const rows = ref<AdminQuestion[]>([])
const knowledgePoints = ref<KnowledgePoint[]>([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const filters = reactive({
  status: undefined as string | undefined,
  source: undefined as string | undefined,
  question_type: undefined as string | undefined,
  knowledge_point_id: undefined as string | undefined,
  keyword: '',
})

const modal = reactive({
  open: false,
  mode: 'create' as 'create' | 'edit' | 'view',
  loading: false,
  id: '',
})

const form = reactive({
  knowledge_point_id: undefined as string | undefined,
  question_type: 'oral',
  difficulty: 2,
  stem: '',
  option_a: '',
  option_b: '',
  option_c: '',
  option_d: '',
  standard_answer: '',
  explanation: '',
  publish: false,
})

const transitionModal = reactive({
  open: false,
  id: '',
  note: '',
  loading: false,
})

const statusOptions = [
  { value: 'draft', label: '草稿' },
  { value: 'pending', label: '待审核' },
  { value: 'approved', label: '已上架' },
  { value: 'offline', label: '已下架' },
  { value: 'rejected', label: '已驳回' },
  { value: 'withdrawn', label: '已撤回' },
]
const sourceOptions = [
  { value: 'admin', label: '管理员' },
  { value: 'parent', label: '家长' },
  { value: 'generated', label: '规则生成' },
]
const typeOptions = [
  { value: 'oral', label: '口算' },
  { value: 'choice', label: '选择' },
  { value: 'judge', label: '判断' },
  { value: 'vertical', label: '竖式' },
  { value: 'application', label: '应用题' },
]

const typeLabels: Record<string, string> = Object.fromEntries(
  typeOptions.map((item) => [item.value, item.label]),
)
const statusLabels: Record<string, string> = Object.fromEntries(
  statusOptions.map((item) => [item.value, item.label]),
)
const statusColor: Record<string, string> = {
  draft: 'default',
  pending: 'gold',
  approved: 'green',
  offline: 'default',
  rejected: 'red',
  withdrawn: 'default',
}

const activeKnowledgePoints = computed(() =>
  knowledgePoints.value.filter((item) => item.status === 'active'),
)
const currentStatus = ref('')
const editable = computed(
  () => modal.mode === 'create' || ['draft', 'pending'].includes(currentStatus.value),
)

const columns = [
  { title: 'ID', dataIndex: 'id', width: 76 },
  { title: '题干', dataIndex: 'stem', ellipsis: true },
  { title: '题型', dataIndex: 'question_type', width: 86 },
  { title: '难度', dataIndex: 'difficulty', width: 70 },
  { title: '状态', dataIndex: 'status', width: 96 },
  { title: '来源', dataIndex: 'source', width: 88 },
  { title: '版本', dataIndex: 'version', width: 70 },
  { title: '更新时间', dataIndex: 'updated_at', width: 170 },
  { title: '操作', dataIndex: 'actions', width: 230, fixed: 'right' },
]

async function loadKnowledgePoints() {
  const data = await request<PageData<KnowledgePoint>>(
    '/admin/knowledge-points?page=1&page_size=100',
  )
  knowledgePoints.value = data.items
}

async function load() {
  loading.value = true
  try {
    const data = await request<PageData<AdminQuestion>>(
      '/admin/questions' +
        toQuery({
          status: filters.status,
          source: filters.source,
          question_type: filters.question_type,
          knowledge_point_id: filters.knowledge_point_id,
          keyword: filters.keyword.trim() || undefined,
          page: page.value,
          page_size: pageSize.value,
        }),
    )
    rows.value = data.items
    total.value = data.total
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载题库失败')
  } finally {
    loading.value = false
  }
}

function resetForm() {
  form.knowledge_point_id = undefined
  form.question_type = 'oral'
  form.difficulty = 2
  form.stem = ''
  form.option_a = ''
  form.option_b = ''
  form.option_c = ''
  form.option_d = ''
  form.standard_answer = ''
  form.explanation = ''
  form.publish = false
}

function openCreate() {
  resetForm()
  currentStatus.value = ''
  modal.mode = 'create'
  modal.id = ''
  modal.open = true
}

function fillForm(question: AdminQuestion) {
  form.knowledge_point_id = question.knowledge_point_id
  form.question_type = question.question_type
  form.difficulty = question.difficulty
  form.stem = question.stem
  form.standard_answer = question.standard_answer || ''
  form.explanation = question.explanation || ''
  form.option_a = question.options?.A || ''
  form.option_b = question.options?.B || ''
  form.option_c = question.options?.C || ''
  form.option_d = question.options?.D || ''
  form.publish = question.status === 'approved'
}

async function openQuestion(question: AdminQuestion) {
  modal.open = true
  modal.id = question.id
  modal.loading = true
  currentStatus.value = question.status
  try {
    const data = await request<AdminQuestion>(`/admin/questions/${question.id}`)
    modal.mode = ['draft', 'pending'].includes(data.status) ? 'edit' : 'view'
    currentStatus.value = data.status
    fillForm(data)
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载题目失败')
    modal.open = false
  } finally {
    modal.loading = false
  }
}

function buildPayload() {
  const payload: Record<string, unknown> = {
    knowledge_point_id: form.knowledge_point_id ? Number(form.knowledge_point_id) : undefined,
    question_type: form.question_type,
    difficulty: form.difficulty,
    stem: form.stem.trim(),
    standard_answer: form.standard_answer.trim(),
    explanation: form.explanation.trim(),
  }
  if (form.question_type === 'choice') {
    const options: Record<string, string> = {}
    if (form.option_a.trim()) options.A = form.option_a.trim()
    if (form.option_b.trim()) options.B = form.option_b.trim()
    if (form.option_c.trim()) options.C = form.option_c.trim()
    if (form.option_d.trim()) options.D = form.option_d.trim()
    payload.options = options
  } else {
    payload.options = null
  }
  return payload
}

async function save() {
  if (!form.knowledge_point_id && modal.mode === 'create') {
    message.warning('请选择知识点')
    return
  }
  if (!form.stem.trim() || !form.standard_answer.trim() || !form.explanation.trim()) {
    message.warning('题干、标准答案、解析不能为空')
    return
  }
  modal.loading = true
  try {
    if (modal.mode === 'create') {
      await request('/admin/questions', {
        method: 'POST',
        body: { ...buildPayload(), publish: form.publish },
      })
      message.success('题目已创建')
    } else {
      const payload = buildPayload()
      delete payload.knowledge_point_id
      delete payload.question_type
      await request(`/admin/questions/${modal.id}`, {
        method: 'PATCH',
        body: payload,
      })
      message.success('题目已更新')
    }
    modal.open = false
    await load()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    modal.loading = false
  }
}

interface AiDraftPreview {
  stem: string
  options: Record<string, string> | null
  question_type: string
  difficulty: number
  standard_answer: string
  explanation: string
}

// AI 出题：只生成草稿，管理员审核后再保存；保存时 publish=false 落为「草稿」状态
const aiDraft = reactive({
  open: false,
  loading: false,
  saving: false,
  knowledge_point_id: undefined as string | undefined,
  question_type: 'oral',
  difficulty: 2,
  draft: null as AiDraftPreview | null,
})

function openAiDraft() {
  aiDraft.open = true
  aiDraft.draft = null
  aiDraft.knowledge_point_id =
    aiDraft.knowledge_point_id || form.knowledge_point_id || activeKnowledgePoints.value[0]?.id
  aiDraft.question_type = 'oral'
  aiDraft.difficulty = 2
}

async function generateAiDraft() {
  if (!aiDraft.knowledge_point_id) {
    message.warning('请选择知识点')
    return
  }
  aiDraft.loading = true
  try {
    aiDraft.draft = await request<AiDraftPreview>('/admin/questions/draft', {
      method: 'POST',
      body: {
        knowledge_point_id: Number(aiDraft.knowledge_point_id),
        question_type: aiDraft.question_type,
        difficulty: aiDraft.difficulty,
      },
    })
    message.success('已生成草稿，请审核')
  } catch (error) {
    message.error(error instanceof Error ? error.message : '生成失败（模型可能不可用）')
  } finally {
    aiDraft.loading = false
  }
}

async function saveAiDraft() {
  const draft = aiDraft.draft
  if (!draft || !aiDraft.knowledge_point_id) {
    return
  }
  aiDraft.saving = true
  try {
    await request('/admin/questions', {
      method: 'POST',
      body: {
        knowledge_point_id: Number(aiDraft.knowledge_point_id),
        question_type: draft.question_type,
        difficulty: draft.difficulty,
        stem: draft.stem,
        options: draft.options || undefined,
        standard_answer: draft.standard_answer,
        explanation: draft.explanation,
        publish: false,
      },
    })
    message.success('已保存为草稿，请在列表中审核上架')
    aiDraft.open = false
    await load()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    aiDraft.saving = false
  }
}

async function transition(record: AdminQuestion, toStatus: string) {
  if (toStatus === 'rejected') {
    transitionModal.open = true
    transitionModal.id = record.id
    transitionModal.note = ''
    return
  }
  try {
    await request(`/admin/questions/${record.id}/transitions`, {
      method: 'POST',
      body: { to_status: toStatus },
    })
    message.success('状态已更新')
    await load()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '状态更新失败')
  }
}

async function rejectQuestion() {
  if (!transitionModal.note.trim()) {
    message.warning('驳回需要填写原因')
    return
  }
  transitionModal.loading = true
  try {
    await request(`/admin/questions/${transitionModal.id}/transitions`, {
      method: 'POST',
      body: { to_status: 'rejected', review_note: transitionModal.note.trim() },
    })
    message.success('已驳回')
    transitionModal.open = false
    await load()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '驳回失败')
  } finally {
    transitionModal.loading = false
  }
}

function onTableChange(pagination: { current?: number; pageSize?: number }) {
  page.value = pagination.current || 1
  pageSize.value = pagination.pageSize || 20
  load()
}

function search() {
  page.value = 1
  load()
}

function resetFilters() {
  filters.status = undefined
  filters.source = undefined
  filters.question_type = undefined
  filters.knowledge_point_id = undefined
  filters.keyword = ''
  search()
}

function questionActions(record: AdminQuestion): string[] {
  if (record.status === 'pending') {
    return record.source === 'parent' ? ['approved', 'rejected'] : ['approved', 'draft']
  }
  if (record.status === 'draft') return ['pending', 'approved']
  if (record.status === 'offline') return ['pending', 'approved']
  if (record.status === 'approved' && record.source !== 'parent') return ['offline']
  return []
}

function actionLabel(action: string): string {
  if (action === 'approved') return '通过/上架'
  if (action === 'rejected') return '驳回'
  if (action === 'pending') return '提交审核'
  if (action === 'draft') return '退回草稿'
  if (action === 'offline') return '下架'
  return action
}

onMounted(async () => {
  try {
    await loadKnowledgePoints()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载知识点失败')
  }
  await load()
})
</script>

<template>
  <div class="page-card">
    <div class="page-head">
      <div>
        <h2 class="page-title">题库管理</h2>
        <div class="page-desc">录入、审核、上架与下架题目；家长投稿通过后进入公共题库。</div>
      </div>
      <div style="display: flex; gap: 8px">
        <a-button @click="openAiDraft">AI 出题</a-button>
        <a-button type="primary" @click="openCreate">新增题目</a-button>
      </div>
    </div>

    <div class="filter-row">
      <a-select
        v-model:value="filters.status"
        :options="statusOptions"
        allow-clear
        placeholder="状态"
        style="width: 120px"
      />
      <a-select
        v-model:value="filters.source"
        :options="sourceOptions"
        allow-clear
        placeholder="来源"
        style="width: 110px"
      />
      <a-select
        v-model:value="filters.question_type"
        :options="typeOptions"
        allow-clear
        placeholder="题型"
        style="width: 110px"
      />
      <a-select
        v-model:value="filters.knowledge_point_id"
        :options="knowledgePoints.map((item) => ({ value: item.id, label: item.name }))"
        allow-clear
        placeholder="知识点"
        style="width: 160px"
      />
      <a-input
        v-model:value="filters.keyword"
        placeholder="搜索题干"
        style="width: 200px"
        allow-clear
        @press-enter="search"
      />
      <a-button type="primary" ghost @click="search">查询</a-button>
      <a-button @click="resetFilters">重置</a-button>
    </div>

    <a-table
      :columns="columns"
      :data-source="rows"
      :loading="loading"
      row-key="id"
      size="middle"
      :scroll="{ x: 1100 }"
      :pagination="{
        current: page,
        pageSize,
        total,
        showSizeChanger: false,
        showTotal: (value: number) => `共 ${value} 道`,
      }"
      @change="onTableChange"
    >
      <template #bodyCell="{ column, record }">
        <template v-if="column.dataIndex === 'question_type'">
          {{ typeLabels[record.question_type] || record.question_type }}
        </template>
        <template v-else-if="column.dataIndex === 'status'">
          <a-tag :color="statusColor[record.status]">
            {{ statusLabels[record.status] || record.status }}
          </a-tag>
        </template>
        <template v-else-if="column.dataIndex === 'source'">
          <a-tag
            :color="record.source === 'parent' ? 'gold' : record.source === 'generated' ? 'purple' : 'blue'"
          >
            {{ record.source === 'parent' ? '家长' : record.source === 'generated' ? '规则生成' : '管理员' }}
          </a-tag>
          <span v-if="record.child_nickname" class="muted">· {{ record.child_nickname }}</span>
        </template>
        <template v-else-if="column.dataIndex === 'updated_at'">
          {{ formatDateTime(record.updated_at) }}
        </template>
        <template v-else-if="column.dataIndex === 'actions'">
          <div class="table-actions">
            <a-button size="small" @click="openQuestion(record)">
              {{ ['draft', 'pending'].includes(record.status) ? '编辑' : '查看' }}
            </a-button>
            <a-button
              v-for="action in questionActions(record)"
              :key="action"
              size="small"
              :danger="action === 'rejected' || action === 'offline'"
              @click="transition(record, action)"
            >
              {{ actionLabel(action) }}
            </a-button>
          </div>
        </template>
      </template>
    </a-table>

    <a-modal
      v-model:open="modal.open"
      :title="modal.mode === 'create' ? '新增题目' : modal.mode === 'edit' ? '编辑题目' : '题目详情'"
      :confirm-loading="modal.loading"
      :footer="editable ? undefined : null"
      width="760px"
      @ok="save"
    >
      <a-spin :spinning="modal.loading">
        <a-form layout="vertical">
          <a-row :gutter="16">
            <a-col :span="12">
              <a-form-item label="知识点" required>
                <a-select
                  v-model:value="form.knowledge_point_id"
                  :options="(modal.mode === 'create' ? activeKnowledgePoints : knowledgePoints).map((item) => ({ value: item.id, label: item.name }))"
                  :disabled="modal.mode !== 'create'"
                  placeholder="选择知识点"
                />
              </a-form-item>
            </a-col>
            <a-col :span="6">
              <a-form-item label="题型" required>
                <a-select v-model:value="form.question_type" :options="typeOptions" :disabled="modal.mode !== 'create'" />
              </a-form-item>
            </a-col>
            <a-col :span="6">
              <a-form-item label="难度">
                <a-input-number v-model:value="form.difficulty" :min="1" :max="5" style="width: 100%" />
              </a-form-item>
            </a-col>
          </a-row>

          <a-form-item label="题干" required>
            <a-textarea v-model:value="form.stem" :rows="3" :disabled="!editable" />
          </a-form-item>

          <template v-if="form.question_type === 'choice'">
            <a-row :gutter="12">
              <a-col :span="6">
                <a-form-item label="选项 A">
                  <a-input v-model:value="form.option_a" :disabled="!editable" placeholder="必填" />
                </a-form-item>
              </a-col>
              <a-col :span="6">
                <a-form-item label="选项 B">
                  <a-input v-model:value="form.option_b" :disabled="!editable" placeholder="必填" />
                </a-form-item>
              </a-col>
              <a-col :span="6">
                <a-form-item label="选项 C">
                  <a-input v-model:value="form.option_c" :disabled="!editable" placeholder="可选" />
                </a-form-item>
              </a-col>
              <a-col :span="6">
                <a-form-item label="选项 D">
                  <a-input v-model:value="form.option_d" :disabled="!editable" placeholder="可选" />
                </a-form-item>
              </a-col>
            </a-row>
          </template>

          <a-row :gutter="16">
            <a-col :span="10">
              <a-form-item label="标准答案" required>
                <a-input v-model:value="form.standard_answer" :disabled="!editable" />
              </a-form-item>
            </a-col>
            <a-col v-if="modal.mode === 'create'" :span="14">
              <a-form-item label="创建后状态">
                <a-switch v-model:checked="form.publish" checked-children="直接上架" un-checked-children="存草稿" />
              </a-form-item>
            </a-col>
          </a-row>

          <a-form-item label="解析" required>
            <a-textarea v-model:value="form.explanation" :rows="4" :disabled="!editable" />
          </a-form-item>
        </a-form>
      </a-spin>
    </a-modal>

    <a-modal
      v-model:open="transitionModal.open"
      title="驳回家长投稿"
      :confirm-loading="transitionModal.loading"
      @ok="rejectQuestion"
    >
      <a-form layout="vertical">
        <a-form-item label="驳回原因" required>
          <a-textarea
            v-model:value="transitionModal.note"
            :rows="3"
            maxlength="255"
            show-count
            placeholder="告诉家长需要修改什么"
          />
        </a-form-item>
      </a-form>
    </a-modal>
  <a-modal
      v-model:open="aiDraft.open"
      title="AI 出题（本地模型，草稿）"
      :confirm-loading="aiDraft.saving"
      :ok-button-props="{ disabled: !aiDraft.draft }"
      ok-text="保存为草稿"
      cancel-text="关闭"
      width="680px"
      @ok="saveAiDraft"
    >
      <a-form layout="vertical">
        <a-row :gutter="16">
          <a-col :span="10">
            <a-form-item label="知识点" required>
              <a-select
                v-model:value="aiDraft.knowledge_point_id"
                :options="activeKnowledgePoints.map((item) => ({ value: item.id, label: item.name }))"
                placeholder="选择知识点"
              />
            </a-form-item>
          </a-col>
          <a-col :span="8">
            <a-form-item label="题型">
              <a-select v-model:value="aiDraft.question_type" :options="typeOptions" />
            </a-form-item>
          </a-col>
          <a-col :span="6">
            <a-form-item label="难度">
              <a-input-number
                v-model:value="aiDraft.difficulty"
                :min="1"
                :max="5"
                style="width: 100%"
              />
            </a-form-item>
          </a-col>
        </a-row>
        <a-space>
          <a-button :loading="aiDraft.loading" @click="generateAiDraft">生成草稿</a-button>
          <span class="page-desc">本地模型生成，约 5–10 秒</span>
        </a-space>
        <a-spin :spinning="aiDraft.loading">
          <div v-if="aiDraft.draft" style="margin-top: 12px; line-height: 1.8">
            <div><strong>题干：</strong>{{ aiDraft.draft.stem }}</div>
            <div v-if="aiDraft.draft.options">
              <strong>选项：</strong>
              <span v-for="(value, key) in aiDraft.draft.options || {}" :key="key">
                {{ key }}. {{ value }}　
              </span>
            </div>
            <div><strong>标准答案：</strong>{{ aiDraft.draft.standard_answer }}</div>
            <div><strong>解析：</strong>{{ aiDraft.draft.explanation }}</div>
            <div class="page-desc">草稿不会直接入库；保存后为「草稿」状态，需审核上架。</div>
          </div>
        </a-spin>
      </a-form>
    </a-modal>
  </div>
</template>

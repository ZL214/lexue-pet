<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import { formatDateTime, request, toQuery } from '@/api/client'
import type { KnowledgePoint, Material, PageData } from '@/api/types'

const activeTab = ref('knowledge')

const kpLoading = ref(false)
const kpRows = ref<KnowledgePoint[]>([])
const kpPage = ref(1)
const kpPageSize = ref(20)
const kpTotal = ref(0)
const kpStatus = ref<string | undefined>()

const kpModal = reactive({
  open: false,
  mode: 'create' as 'create' | 'edit',
  loading: false,
  id: '',
})
const kpForm = reactive({
  code: '',
  name: '',
  description: '',
  sort_order: 0,
  status: 'active',
})

const materialLoading = ref(false)
const materialRows = ref<Material[]>([])
const materialPage = ref(1)
const materialPageSize = ref(20)
const materialTotal = ref(0)
const materialFilters = reactive({
  knowledge_point_id: undefined as string | undefined,
  status: undefined as string | undefined,
  index_status: undefined as string | undefined,
})

const materialModal = reactive({
  open: false,
  mode: 'create' as 'create' | 'edit' | 'view',
  loading: false,
  id: '',
  status: '',
})
const materialForm = reactive({
  knowledge_point_id: undefined as string | undefined,
  title: '',
  content: '',
})

const statusOptions = [
  { value: 'draft', label: '草稿' },
  { value: 'pending', label: '待审核' },
  { value: 'approved', label: '已上架' },
  { value: 'disabled', label: '已停用' },
]
const indexOptions = [
  { value: 'pending', label: '待索引' },
  { value: 'indexed', label: '已索引' },
  { value: 'failed', label: '索引失败' },
]
const materialStatusColor: Record<string, string> = {
  draft: 'default',
  pending: 'gold',
  approved: 'green',
  disabled: 'default',
}
const indexColor: Record<string, string> = {
  pending: 'gold',
  indexed: 'green',
  failed: 'red',
}

const kpColumns = [
  { title: 'ID', dataIndex: 'id', width: 70 },
  { title: '编码', dataIndex: 'code', width: 120 },
  { title: '名称', dataIndex: 'name' },
  { title: '排序', dataIndex: 'sort_order', width: 70 },
  { title: '状态', dataIndex: 'status', width: 90 },
  { title: '更新时间', dataIndex: 'updated_at', width: 170 },
  { title: '操作', dataIndex: 'actions', width: 100 },
]

const materialColumns = [
  { title: 'ID', dataIndex: 'id', width: 70 },
  { title: '标题', dataIndex: 'title', ellipsis: true },
  { title: '知识点', dataIndex: 'knowledge_point_id', width: 150 },
  { title: '状态', dataIndex: 'status', width: 90 },
  { title: '版本', dataIndex: 'version', width: 70 },
  { title: '索引', dataIndex: 'index_status', width: 90 },
  { title: '更新时间', dataIndex: 'updated_at', width: 170 },
  { title: '操作', dataIndex: 'actions', width: 260, fixed: 'right' },
]

async function loadKnowledgePoints() {
  kpLoading.value = true
  try {
    const data = await request<PageData<KnowledgePoint>>(
      '/admin/knowledge-points' +
        toQuery({
          status: kpStatus.value,
          page: kpPage.value,
          page_size: kpPageSize.value,
        }),
    )
    kpRows.value = data.items
    kpTotal.value = data.total
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载知识点失败')
  } finally {
    kpLoading.value = false
  }
}

async function loadMaterials() {
  materialLoading.value = true
  try {
    const data = await request<PageData<Material>>(
      '/admin/knowledge-materials' +
        toQuery({
          knowledge_point_id: materialFilters.knowledge_point_id,
          status: materialFilters.status,
          index_status: materialFilters.index_status,
          page: materialPage.value,
          page_size: materialPageSize.value,
        }),
    )
    materialRows.value = data.items
    materialTotal.value = data.total
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载学习资料失败')
  } finally {
    materialLoading.value = false
  }
}

function openKpCreate() {
  kpModal.mode = 'create'
  kpModal.id = ''
  kpForm.code = ''
  kpForm.name = ''
  kpForm.description = ''
  kpForm.sort_order = 0
  kpForm.status = 'active'
  kpModal.open = true
}

function openKpEdit(row: KnowledgePoint) {
  kpModal.mode = 'edit'
  kpModal.id = row.id
  kpForm.code = row.code
  kpForm.name = row.name
  kpForm.description = row.description || ''
  kpForm.sort_order = row.sort_order
  kpForm.status = row.status
  kpModal.open = true
}

async function saveKp() {
  if (!kpForm.code.trim() || !kpForm.name.trim()) {
    message.warning('编码和名称不能为空')
    return
  }
  kpModal.loading = true
  try {
    if (kpModal.mode === 'create') {
      await request('/admin/knowledge-points', {
        method: 'POST',
        body: {
          code: kpForm.code.trim(),
          name: kpForm.name.trim(),
          description: kpForm.description.trim() || null,
          sort_order: kpForm.sort_order,
        },
      })
      message.success('知识点已创建')
    } else {
      await request(`/admin/knowledge-points/${kpModal.id}`, {
        method: 'PATCH',
        body: {
          name: kpForm.name.trim(),
          description: kpForm.description.trim() || null,
          sort_order: kpForm.sort_order,
          status: kpForm.status,
        },
      })
      message.success('知识点已更新')
    }
    kpModal.open = false
    await loadKnowledgePoints()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    kpModal.loading = false
  }
}

function openMaterialCreate() {
  materialModal.mode = 'create'
  materialModal.id = ''
  materialModal.status = ''
  materialForm.knowledge_point_id = undefined
  materialForm.title = ''
  materialForm.content = ''
  materialModal.open = true
}

async function openMaterial(row: Material) {
  materialModal.open = true
  materialModal.id = row.id
  materialModal.loading = true
  materialModal.status = row.status
  try {
    const data = await request<Material>(`/admin/knowledge-materials/${row.id}`)
    materialModal.mode = ['draft', 'pending'].includes(data.status) ? 'edit' : 'view'
    materialForm.knowledge_point_id = data.knowledge_point_id
    materialForm.title = data.title
    materialForm.content = data.content || ''
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载资料失败')
    materialModal.open = false
  } finally {
    materialModal.loading = false
  }
}

async function saveMaterial() {
  if (!materialForm.knowledge_point_id && materialModal.mode === 'create') {
    message.warning('请选择知识点')
    return
  }
  if (!materialForm.title.trim() || !materialForm.content.trim()) {
    message.warning('标题和正文不能为空')
    return
  }
  materialModal.loading = true
  try {
    if (materialModal.mode === 'create') {
      await request('/admin/knowledge-materials', {
        method: 'POST',
        body: {
          knowledge_point_id: Number(materialForm.knowledge_point_id),
          title: materialForm.title.trim(),
          content: materialForm.content.trim(),
        },
      })
      message.success('资料已创建（草稿）')
    } else {
      await request(`/admin/knowledge-materials/${materialModal.id}`, {
        method: 'PATCH',
        body: {
          title: materialForm.title.trim(),
          content: materialForm.content.trim(),
        },
      })
      message.success('资料已更新')
    }
    materialModal.open = false
    await loadMaterials()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    materialModal.loading = false
  }
}

async function transitionMaterial(row: Material, toStatus: string) {
  try {
    await request(`/admin/knowledge-materials/${row.id}/transitions`, {
      method: 'POST',
      body: { to_status: toStatus },
    })
    message.success('资料状态已更新')
    await loadMaterials()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '状态更新失败')
  }
}

async function reindexMaterial(row: Material) {
  try {
    await request(`/admin/knowledge-materials/${row.id}/reindex`, { method: 'POST' })
    message.success('已提交重建索引（待辅导索引脚本执行）')
    await loadMaterials()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '重建索引失败')
  }
}

function materialActions(row: Material): string[] {
  if (row.status === 'draft') return ['pending']
  if (row.status === 'pending') return ['approved', 'draft']
  if (row.status === 'approved') return ['disabled', 'reindex']
  if (row.status === 'disabled') return ['pending']
  return []
}

function materialActionLabel(action: string): string {
  if (action === 'pending') return '提交审核'
  if (action === 'approved') return '通过'
  if (action === 'draft') return '退回草稿'
  if (action === 'disabled') return '停用'
  if (action === 'reindex') return '重建索引'
  return action
}

function kpName(id: string): string {
  return kpRows.value.find((item) => item.id === id)?.name || id
}

function onKpTableChange(pagination: { current?: number }) {
  kpPage.value = pagination.current || 1
  loadKnowledgePoints()
}

function onMaterialTableChange(pagination: { current?: number }) {
  materialPage.value = pagination.current || 1
  loadMaterials()
}

onMounted(async () => {
  await loadKnowledgePoints()
  await loadMaterials()
})
</script>

<template>
  <div class="page-card">
    <div class="page-head">
      <div>
        <h2 class="page-title">知识点与学习资料</h2>
        <div class="page-desc">维护知识点状态与学习资料；资料通过审核后等待辅导索引脚本写入向量库。</div>
      </div>
    </div>

    <a-tabs v-model:activeKey="activeTab">
      <a-tab-pane key="knowledge" tab="知识点">
        <div class="filter-row">
          <a-select
            v-model:value="kpStatus"
            :options="[
              { value: 'active', label: '启用' },
              { value: 'disabled', label: '停用' },
            ]"
            allow-clear
            placeholder="状态"
            style="width: 120px"
            @change="loadKnowledgePoints"
          />
          <a-button type="primary" @click="openKpCreate">新增知识点</a-button>
        </div>

        <a-table
          :columns="kpColumns"
          :data-source="kpRows"
          :loading="kpLoading"
          row-key="id"
          size="middle"
          :pagination="{ current: kpPage, pageSize: kpPageSize, total: kpTotal, showSizeChanger: false }"
          @change="onKpTableChange"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.dataIndex === 'status'">
              <a-tag :color="record.status === 'active' ? 'green' : 'default'">
                {{ record.status === 'active' ? '启用' : '停用' }}
              </a-tag>
            </template>
            <template v-else-if="column.dataIndex === 'updated_at'">
              {{ formatDateTime(record.updated_at) }}
            </template>
            <template v-else-if="column.dataIndex === 'actions'">
              <a-button size="small" @click="openKpEdit(record)">编辑</a-button>
            </template>
          </template>
        </a-table>
      </a-tab-pane>

      <a-tab-pane key="materials" tab="学习资料">
        <div class="filter-row">
          <a-select
            v-model:value="materialFilters.knowledge_point_id"
            :options="kpRows.map((item) => ({ value: item.id, label: item.name }))"
            allow-clear
            placeholder="知识点"
            style="width: 160px"
            @change="loadMaterials"
          />
          <a-select
            v-model:value="materialFilters.status"
            :options="statusOptions"
            allow-clear
            placeholder="状态"
            style="width: 120px"
            @change="loadMaterials"
          />
          <a-select
            v-model:value="materialFilters.index_status"
            :options="indexOptions"
            allow-clear
            placeholder="索引状态"
            style="width: 120px"
            @change="loadMaterials"
          />
          <a-button type="primary" @click="openMaterialCreate">新增资料</a-button>
        </div>

        <a-table
          :columns="materialColumns"
          :data-source="materialRows"
          :loading="materialLoading"
          row-key="id"
          size="middle"
          :scroll="{ x: 1050 }"
          :pagination="{
            current: materialPage,
            pageSize: materialPageSize,
            total: materialTotal,
            showSizeChanger: false,
          }"
          @change="onMaterialTableChange"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.dataIndex === 'knowledge_point_id'">
              {{ kpName(record.knowledge_point_id) }}
            </template>
            <template v-else-if="column.dataIndex === 'status'">
              <a-tag :color="materialStatusColor[record.status]">
                {{ statusOptions.find((item) => item.value === record.status)?.label || record.status }}
              </a-tag>
            </template>
            <template v-else-if="column.dataIndex === 'index_status'">
              <a-tag :color="indexColor[record.index_status]">
                {{ indexOptions.find((item) => item.value === record.index_status)?.label || record.index_status }}
              </a-tag>
            </template>
            <template v-else-if="column.dataIndex === 'updated_at'">
              {{ formatDateTime(record.updated_at) }}
            </template>
            <template v-else-if="column.dataIndex === 'actions'">
              <div class="table-actions">
                <a-button size="small" @click="openMaterial(record)">
                  {{ ['draft', 'pending'].includes(record.status) ? '编辑' : '查看' }}
                </a-button>
                <a-button
                  v-for="action in materialActions(record)"
                  :key="action"
                  size="small"
                  :danger="action === 'disabled'"
                  @click="action === 'reindex' ? reindexMaterial(record) : transitionMaterial(record, action)"
                >
                  {{ materialActionLabel(action) }}
                </a-button>
              </div>
            </template>
          </template>
        </a-table>
      </a-tab-pane>
    </a-tabs>

    <a-modal
      v-model:open="kpModal.open"
      :title="kpModal.mode === 'create' ? '新增知识点' : '编辑知识点'"
      :confirm-loading="kpModal.loading"
      @ok="saveKp"
    >
      <a-form layout="vertical">
        <a-form-item label="编码" required>
          <a-input v-model:value="kpForm.code" :disabled="kpModal.mode === 'edit'" placeholder="例如 add100" />
        </a-form-item>
        <a-form-item label="名称" required>
          <a-input v-model:value="kpForm.name" placeholder="例如 100以内加减" />
        </a-form-item>
        <a-form-item label="说明">
          <a-textarea v-model:value="kpForm.description" :rows="2" />
        </a-form-item>
        <a-row :gutter="16">
          <a-col :span="12">
            <a-form-item label="排序">
              <a-input-number v-model:value="kpForm.sort_order" style="width: 100%" />
            </a-form-item>
          </a-col>
          <a-col v-if="kpModal.mode === 'edit'" :span="12">
            <a-form-item label="状态">
              <a-select v-model:value="kpForm.status" :options="[{ value: 'active', label: '启用' }, { value: 'disabled', label: '停用' }]" />
            </a-form-item>
          </a-col>
        </a-row>
      </a-form>
    </a-modal>

    <a-modal
      v-model:open="materialModal.open"
      :title="materialModal.mode === 'create' ? '新增学习资料' : materialModal.mode === 'edit' ? '编辑学习资料' : '学习资料详情'"
      :confirm-loading="materialModal.loading"
      :footer="materialModal.mode === 'view' ? null : undefined"
      width="760px"
      @ok="saveMaterial"
    >
      <a-spin :spinning="materialModal.loading">
        <a-form layout="vertical">
          <a-form-item label="知识点" required>
            <a-select
              v-model:value="materialForm.knowledge_point_id"
              :options="kpRows.filter((item) => item.status === 'active').map((item) => ({ value: item.id, label: item.name }))"
              :disabled="materialModal.mode !== 'create'"
              placeholder="选择知识点"
            />
          </a-form-item>
          <a-form-item label="标题" required>
            <a-input v-model:value="materialForm.title" :disabled="materialModal.mode === 'view'" />
          </a-form-item>
          <a-form-item label="正文" required>
            <a-textarea
              v-model:value="materialForm.content"
              :rows="14"
              :disabled="materialModal.mode === 'view'"
              placeholder="纯文本或 Markdown；后续切块写入向量库"
            />
          </a-form-item>
        </a-form>
      </a-spin>
    </a-modal>
  </div>
</template>

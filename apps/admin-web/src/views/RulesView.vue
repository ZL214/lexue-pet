<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { message } from 'ant-design-vue'
import { formatDateTime, request } from '@/api/client'
import { fetchPetStageAssets, updatePetStageAsset } from '@/api/petStageAssets'
import type { BadgeItem, PageData, PetSkinItem, PetStage, RuleConfigItem } from '@/api/types'

const activeTab = ref('rules')

interface PetStageRow {
  stage: PetStage
  label: string
  asset_path: string
  saving: boolean
}

const stageLoading = ref(false)
const stageRows = reactive<PetStageRow[]>([
  { stage: 1, label: '幼年', asset_path: '', saving: false },
  { stage: 2, label: '成年', asset_path: '', saving: false },
  { stage: 3, label: '完全体', asset_path: '', saving: false },
])

const ruleLoading = ref(false)
const rules = ref<RuleConfigItem[]>([])
const ruleModal = reactive({
  open: false,
  loading: false,
  key: '',
  group: '',
  description: '',
  valueText: '',
})

const badgeLoading = ref(false)
const badges = ref<BadgeItem[]>([])
const badgeModal = reactive({
  open: false,
  mode: 'create' as 'create' | 'edit',
  loading: false,
  id: '',
})
const badgeForm = reactive({
  code: '',
  name: '',
  description: '',
  condition_type: 'task_completed_count',
  operator: '>=',
  value: 1,
  reward_points: 10,
  status: 'active',
  sort_order: 0,
})

const skinLoading = ref(false)
const skins = ref<PetSkinItem[]>([])
const skinModal = reactive({
  open: false,
  mode: 'create' as 'create' | 'edit',
  loading: false,
  id: '',
})
const skinForm = reactive({
  code: '',
  name: '',
  asset_path: '',
  status: 'active',
  sort_order: 0,
})

const conditionTypeOptions = [
  { value: 'task_completed_count', label: '完成任务数' },
  { value: 'pet_stage', label: '宠物阶段' },
]
const operatorOptions = [
  { value: '>=', label: '≥' },
  { value: '>', label: '>' },
  { value: '==', label: '=' },
]

const ruleColumns = [
  { title: '分组', dataIndex: 'config_group', width: 110 },
  { title: '键', dataIndex: 'config_key', width: 250 },
  { title: '当前值', dataIndex: 'config_value' },
  { title: '说明', dataIndex: 'description' },
  { title: '更新时间', dataIndex: 'updated_at', width: 170 },
  { title: '操作', dataIndex: 'actions', width: 90 },
]

const badgeColumns = [
  { title: 'ID', dataIndex: 'id', width: 70 },
  { title: '编码', dataIndex: 'code', width: 140 },
  { title: '名称', dataIndex: 'name' },
  { title: '条件', dataIndex: 'condition' },
  { title: '奖励积分', dataIndex: 'reward_points', width: 100 },
  { title: '状态', dataIndex: 'status', width: 90 },
  { title: '操作', dataIndex: 'actions', width: 90 },
]

const skinColumns = [
  { title: 'ID', dataIndex: 'id', width: 70 },
  { title: '编码', dataIndex: 'code', width: 140 },
  { title: '名称', dataIndex: 'name' },
  { title: '配饰路径', dataIndex: 'asset_path' },
  { title: '排序', dataIndex: 'sort_order', width: 70 },
  { title: '状态', dataIndex: 'status', width: 90 },
  { title: '操作', dataIndex: 'actions', width: 90 },
]

async function loadRules() {
  ruleLoading.value = true
  try {
    const data = await request<{ items: RuleConfigItem[] }>('/admin/rule-configs')
    rules.value = data.items
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载规则失败')
  } finally {
    ruleLoading.value = false
  }
}

async function loadBadges() {
  badgeLoading.value = true
  try {
    const data = await request<PageData<BadgeItem>>('/admin/badges?page=1&page_size=100')
    badges.value = data.items
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载徽章失败')
  } finally {
    badgeLoading.value = false
  }
}

async function loadSkins() {
  skinLoading.value = true
  try {
    const data = await request<PageData<PetSkinItem>>(
      '/admin/pet-skins?page=1&page_size=100',
    )
    skins.value = data.items
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载外观失败')
  } finally {
    skinLoading.value = false
  }
}

async function loadStageAssets() {
  stageLoading.value = true
  try {
    const items = await fetchPetStageAssets()
    for (const row of stageRows) {
      row.asset_path = items.find((item) => item.stage === row.stage)?.asset_path || ''
    }
  } catch (error) {
    message.error(error instanceof Error ? error.message : '加载阶段形象失败')
  } finally {
    stageLoading.value = false
  }
}

async function saveStageAsset(row: PetStageRow) {
  const assetPath = row.asset_path.trim()
  if (!assetPath) {
    message.warning('素材路径不能为空')
    return
  }
  row.saving = true
  try {
    await updatePetStageAsset(row.stage, assetPath)
    message.success('已保存')
    await loadStageAssets()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    row.saving = false
  }
}

function openRule(row: RuleConfigItem) {
  ruleModal.open = true
  ruleModal.key = row.config_key
  ruleModal.group = row.config_group
  ruleModal.description = row.description || ''
  ruleModal.valueText = JSON.stringify(row.config_value, null, 2)
}

async function saveRule() {
  let parsed: unknown
  try {
    parsed = JSON.parse(ruleModal.valueText)
  } catch {
    message.error('配置值必须是合法 JSON，例如 30 或 {"value": 5}')
    return
  }
  ruleModal.loading = true
  try {
    await request(`/admin/rule-configs/${encodeURIComponent(ruleModal.key)}`, {
      method: 'PUT',
      body: { config_value: parsed, description: ruleModal.description || null },
    })
    message.success('规则已更新')
    ruleModal.open = false
    await loadRules()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    ruleModal.loading = false
  }
}

function openBadgeCreate() {
  badgeModal.mode = 'create'
  badgeModal.id = ''
  badgeForm.code = ''
  badgeForm.name = ''
  badgeForm.description = ''
  badgeForm.condition_type = 'task_completed_count'
  badgeForm.operator = '>='
  badgeForm.value = 1
  badgeForm.reward_points = 10
  badgeForm.status = 'active'
  badgeForm.sort_order = 0
  badgeModal.open = true
}

function openBadgeEdit(row: BadgeItem) {
  badgeModal.mode = 'edit'
  badgeModal.id = row.id
  badgeForm.code = row.code
  badgeForm.name = row.name
  badgeForm.description = row.description || ''
  badgeForm.condition_type = row.condition.type
  badgeForm.operator = row.condition.operator
  badgeForm.value = row.condition.value
  badgeForm.reward_points = row.reward_points
  badgeForm.status = row.status
  badgeForm.sort_order = row.sort_order
  badgeModal.open = true
}

async function saveBadge() {
  if (!badgeForm.code.trim() || !badgeForm.name.trim()) {
    message.warning('编码和名称不能为空')
    return
  }
  badgeModal.loading = true
  try {
    const condition = {
      type: badgeForm.condition_type,
      operator: badgeForm.operator,
      value: badgeForm.value,
    }
    if (badgeModal.mode === 'create') {
      await request('/admin/badges', {
        method: 'POST',
        body: {
          code: badgeForm.code.trim(),
          name: badgeForm.name.trim(),
          description: badgeForm.description.trim() || null,
          condition,
          reward_points: badgeForm.reward_points,
          sort_order: badgeForm.sort_order,
        },
      })
      message.success('徽章已创建')
    } else {
      await request(`/admin/badges/${badgeModal.id}`, {
        method: 'PATCH',
        body: {
          name: badgeForm.name.trim(),
          description: badgeForm.description.trim() || null,
          condition,
          reward_points: badgeForm.reward_points,
          status: badgeForm.status,
          sort_order: badgeForm.sort_order,
        },
      })
      message.success('徽章已更新')
    }
    badgeModal.open = false
    await loadBadges()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    badgeModal.loading = false
  }
}

function openSkinCreate() {
  skinModal.mode = 'create'
  skinModal.id = ''
  skinForm.code = ''
  skinForm.name = ''
  skinForm.asset_path = ''
  skinForm.status = 'active'
  skinForm.sort_order = 0
  skinModal.open = true
}

function openSkinEdit(row: PetSkinItem) {
  skinModal.mode = 'edit'
  skinModal.id = row.id
  skinForm.code = row.code
  skinForm.name = row.name
  skinForm.asset_path = row.asset_path
  skinForm.status = row.status
  skinForm.sort_order = row.sort_order
  skinModal.open = true
}

async function saveSkin() {
  // 「原样」不佩戴配饰，asset_path 允许留空
  if (!skinForm.code.trim() || !skinForm.name.trim()) {
    message.warning('编码和名称不能为空')
    return
  }
  skinModal.loading = true
  try {
    if (skinModal.mode === 'create') {
      await request('/admin/pet-skins', {
        method: 'POST',
        body: {
          code: skinForm.code.trim(),
          name: skinForm.name.trim(),
          asset_path: skinForm.asset_path.trim(),
          sort_order: skinForm.sort_order,
        },
      })
      message.success('外观已创建')
    } else {
      await request(`/admin/pet-skins/${skinModal.id}`, {
        method: 'PATCH',
        body: {
          name: skinForm.name.trim(),
          asset_path: skinForm.asset_path.trim(),
          status: skinForm.status,
          sort_order: skinForm.sort_order,
        },
      })
      message.success('外观已更新')
    }
    skinModal.open = false
    await loadSkins()
  } catch (error) {
    message.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    skinModal.loading = false
  }
}

function conditionText(condition: BadgeItem['condition']): string {
  const type = conditionTypeOptions.find((item) => item.value === condition.type)?.label || condition.type
  return `${type} ${condition.operator} ${condition.value}`
}

onMounted(async () => {
  await Promise.all([loadRules(), loadBadges(), loadSkins(), loadStageAssets()])
})
</script>

<template>
  <div class="page-card">
    <div class="page-head">
      <div>
        <h2 class="page-title">规则配置</h2>
        <div class="page-desc">积分、上限、成长阈值、徽章、宠物阶段形象与配饰外观；修改只影响未来数据。</div>
      </div>
    </div>

    <a-tabs v-model:activeKey="activeTab">
      <a-tab-pane key="rules" tab="积分与上限">
        <a-table
          :columns="ruleColumns"
          :data-source="rules"
          :loading="ruleLoading"
          row-key="config_key"
          size="middle"
          :pagination="false"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.dataIndex === 'config_value'">
              <span class="json-cell">{{ JSON.stringify(record.config_value) }}</span>
            </template>
            <template v-else-if="column.dataIndex === 'updated_at'">
              {{ formatDateTime(record.updated_at) }}
            </template>
            <template v-else-if="column.dataIndex === 'actions'">
              <a-button size="small" @click="openRule(record)">修改</a-button>
            </template>
          </template>
        </a-table>
      </a-tab-pane>

      <a-tab-pane key="badges" tab="徽章">
        <div class="filter-row">
          <a-button type="primary" @click="openBadgeCreate">新增徽章</a-button>
        </div>
        <a-table
          :columns="badgeColumns"
          :data-source="badges"
          :loading="badgeLoading"
          row-key="id"
          size="middle"
          :pagination="false"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.dataIndex === 'condition'">
              {{ conditionText(record.condition) }}
            </template>
            <template v-else-if="column.dataIndex === 'status'">
              <a-tag :color="record.status === 'active' ? 'green' : 'default'">
                {{ record.status === 'active' ? '启用' : '停用' }}
              </a-tag>
            </template>
            <template v-else-if="column.dataIndex === 'actions'">
              <a-button size="small" @click="openBadgeEdit(record)">编辑</a-button>
            </template>
          </template>
        </a-table>
      </a-tab-pane>

      <a-tab-pane key="skins" tab="宠物外观">
        <a-card size="small" class="stage-card" title="阶段形象">
          <div class="stage-hint muted">
            三个成长阶段各一张位图，路径相对素材根目录，例如 pets/dragon/s1.png；保存后立即生效。
          </div>
          <a-spin :spinning="stageLoading">
            <div v-for="row in stageRows" :key="row.stage" class="stage-row">
              <span class="stage-label">{{ row.label }}</span>
              <a-input
                v-model:value="row.asset_path"
                class="stage-input"
                :maxlength="512"
                placeholder="例如 pets/dragon/s1.png"
              />
              <a-button type="primary" :loading="row.saving" @click="saveStageAsset(row)">
                保存
              </a-button>
            </div>
          </a-spin>
        </a-card>

        <a-alert
          class="skin-tip"
          type="info"
          show-icon
          message="素材路径现在是「配饰」路径（如 pets/accessories/halo.png）；「原样」表示不佩戴配饰，留空即可。"
        />

        <div class="filter-row">
          <a-button type="primary" @click="openSkinCreate">新增外观</a-button>
        </div>
        <a-table
          :columns="skinColumns"
          :data-source="skins"
          :loading="skinLoading"
          row-key="id"
          size="middle"
          :pagination="false"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.dataIndex === 'asset_path'">
              <span v-if="record.asset_path">{{ record.asset_path }}</span>
              <span v-else class="muted">原样（留空）</span>
            </template>
            <template v-else-if="column.dataIndex === 'status'">
              <a-tag :color="record.status === 'active' ? 'green' : 'default'">
                {{ record.status === 'active' ? '启用' : '停用' }}
              </a-tag>
            </template>
            <template v-else-if="column.dataIndex === 'actions'">
              <a-button size="small" @click="openSkinEdit(record)">编辑</a-button>
            </template>
          </template>
        </a-table>
      </a-tab-pane>
    </a-tabs>

    <a-modal
      v-model:open="ruleModal.open"
      :title="`修改规则 · ${ruleModal.key}`"
      :confirm-loading="ruleModal.loading"
      width="620px"
      @ok="saveRule"
    >
      <a-form layout="vertical">
        <a-form-item label="分组">
          <a-input :value="ruleModal.group" disabled />
        </a-form-item>
        <a-form-item label="配置值（JSON）" required>
          <a-textarea v-model:value="ruleModal.valueText" :rows="6" />
        </a-form-item>
        <a-form-item label="说明">
          <a-input v-model:value="ruleModal.description" />
        </a-form-item>
      </a-form>
    </a-modal>

    <a-modal
      v-model:open="badgeModal.open"
      :title="badgeModal.mode === 'create' ? '新增徽章' : '编辑徽章'"
      :confirm-loading="badgeModal.loading"
      @ok="saveBadge"
    >
      <a-form layout="vertical">
        <a-row :gutter="16">
          <a-col :span="12">
            <a-form-item label="编码" required>
              <a-input v-model:value="badgeForm.code" :disabled="badgeModal.mode === 'edit'" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="名称" required>
              <a-input v-model:value="badgeForm.name" />
            </a-form-item>
          </a-col>
        </a-row>
        <a-form-item label="说明">
          <a-input v-model:value="badgeForm.description" />
        </a-form-item>
        <a-row :gutter="12">
          <a-col :span="10">
            <a-form-item label="条件类型">
              <a-select v-model:value="badgeForm.condition_type" :options="conditionTypeOptions" />
            </a-form-item>
          </a-col>
          <a-col :span="6">
            <a-form-item label="比较">
              <a-select v-model:value="badgeForm.operator" :options="operatorOptions" />
            </a-form-item>
          </a-col>
          <a-col :span="8">
            <a-form-item label="值">
              <a-input-number v-model:value="badgeForm.value" :min="0" style="width: 100%" />
            </a-form-item>
          </a-col>
        </a-row>
        <a-row :gutter="16">
          <a-col :span="8">
            <a-form-item label="奖励积分">
              <a-input-number v-model:value="badgeForm.reward_points" :min="0" style="width: 100%" />
            </a-form-item>
          </a-col>
          <a-col :span="8">
            <a-form-item label="排序">
              <a-input-number v-model:value="badgeForm.sort_order" style="width: 100%" />
            </a-form-item>
          </a-col>
          <a-col v-if="badgeModal.mode === 'edit'" :span="8">
            <a-form-item label="状态">
              <a-select v-model:value="badgeForm.status" :options="[{ value: 'active', label: '启用' }, { value: 'disabled', label: '停用' }]" />
            </a-form-item>
          </a-col>
        </a-row>
      </a-form>
    </a-modal>

    <a-modal
      v-model:open="skinModal.open"
      :title="skinModal.mode === 'create' ? '新增宠物外观' : '编辑宠物外观'"
      :confirm-loading="skinModal.loading"
      @ok="saveSkin"
    >
      <a-form layout="vertical">
        <a-row :gutter="16">
          <a-col :span="12">
            <a-form-item label="编码" required>
              <a-input v-model:value="skinForm.code" :disabled="skinModal.mode === 'edit'" />
            </a-form-item>
          </a-col>
          <a-col :span="12">
            <a-form-item label="名称" required>
              <a-input v-model:value="skinForm.name" />
            </a-form-item>
          </a-col>
        </a-row>
        <a-form-item label="配饰路径（「原样」留空）">
          <a-input v-model:value="skinForm.asset_path" placeholder="例如 pets/accessories/halo.png" />
        </a-form-item>
        <a-row :gutter="16">
          <a-col :span="12">
            <a-form-item label="排序">
              <a-input-number v-model:value="skinForm.sort_order" style="width: 100%" />
            </a-form-item>
          </a-col>
          <a-col v-if="skinModal.mode === 'edit'" :span="12">
            <a-form-item label="状态">
              <a-select v-model:value="skinForm.status" :options="[{ value: 'active', label: '启用' }, { value: 'disabled', label: '停用' }]" />
            </a-form-item>
          </a-col>
        </a-row>
      </a-form>
    </a-modal>
  </div>
</template>

<style scoped>
.stage-card {
  margin-bottom: 14px;
}

.stage-hint {
  font-size: 12px;
  margin-bottom: 10px;
}

.stage-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 6px 0;
}

.stage-label {
  flex: none;
  width: 64px;
  font-weight: 700;
}

.stage-input {
  flex: 1;
}

.skin-tip {
  margin-bottom: 14px;
}
</style>

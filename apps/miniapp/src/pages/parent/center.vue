<template>
  <view class="page parent-page">
    <view class="parent-head">
      <view class="grow">
        <text class="h1 kaiti">家长中心</text>
        <text class="small muted parent-sub">
          {{ child ? `${child.nickname} · ${child.grade} · ${child.subject}` : '还没有孩子档案' }}
        </text>
      </view>
      <text class="chip chip-sticky">家长模式</text>
    </view>

    <view class="parent-tabs">
      <view
        v-for="item in tabs"
        :key="item.key"
        class="ptab"
        :class="{ active: tab === item.key }"
        @tap="switchTab(item.key)"
      >
        {{ item.label }}
      </view>
    </view>

    <view v-if="loading" class="card loading-card">
      <text class="muted">正在加载…</text>
    </view>

    <template v-else>
      <!-- 概览 -->
      <template v-if="tab === 'overview'">
        <view class="window-row">
          <view
            v-for="item in windowOptions"
            :key="item.key"
            class="wchip"
            :class="{ active: windowKey === item.key }"
            @tap="changeWindow(item.key)"
          >
            {{ item.label }}
          </view>
        </view>

        <view class="card task-card">
          <view class="spread">
            <view>
              <text class="h2 kaiti">任务完成</text>
              <text class="small muted block-sub">近段时间的每日任务完成情况</text>
            </view>
            <text class="big-rate">{{ taskPercent }}<text class="big-unit">%</text></text>
          </view>
          <view class="bar task-bar">
            <view class="bar-inner" :style="{ width: taskPercent + '%' }" />
          </view>
          <view class="spread task-foot">
            <text class="small muted">完成 {{ overview?.task_completion.completed ?? 0 }} / {{ overview?.task_completion.total ?? 0 }} 天</text>
            <text class="small muted">今日辅导 {{ overview?.tutoring.today_used ?? 0 }} / {{ overview?.tutoring.daily_limit ?? 5 }} 次</text>
          </view>
        </view>

        <view class="stat-grid">
          <view class="stat-card">
            <text class="s-k">首答正确率</text>
            <text class="s-v">{{ firstPercent }}<text class="s-unit">%</text></text>
            <text class="s-sub">独立作答情况</text>
          </view>
          <view class="stat-card">
            <text class="s-k">最终正确率</text>
            <text class="s-v">{{ finalPercent }}<text class="s-unit">%</text></text>
            <text class="s-sub">含订正后的结果</text>
          </view>
          <view class="stat-card">
            <text class="s-k">有效学习</text>
            <text class="s-v">{{ overview?.effective_learning.answers ?? 0 }}<text class="s-unit">次作答</text></text>
            <text class="s-sub">独立改正 {{ overview?.effective_learning.independent_corrections ?? 0 }} 题</text>
          </view>
          <view class="stat-card">
            <text class="s-k">待复习错题</text>
            <text class="s-v">{{ overview?.wrong_question_count ?? 0 }}<text class="s-unit">道</text></text>
            <text class="s-sub">答对一次就掌握</text>
          </view>
        </view>

        <view class="section-head">
          <text class="h2 kaiti">知识点表现</text>
          <text class="small muted">{{ windowLabel }} · 正确率</text>
        </view>
        <view class="card kp-list">
          <view v-if="!knowledgeRows.length" class="empty-line">还没有作答记录。</view>
          <view v-for="row in knowledgeRows" :key="row.knowledge_point_id" class="kp-row">
            <view class="spread">
              <text class="kp-name">{{ row.name }}</text>
              <text class="small muted">首答 {{ percentText(row.first_rate) }} · 最终 {{ percentText(row.final_rate) }}</text>
            </view>
            <view class="bar kp-bar">
              <view class="bar-inner" :style="{ width: percentText(row.final_rate) }" />
            </view>
            <text class="small muted kp-sub">作答 {{ row.total_answered }} 题 · 错题 {{ row.wrong_count }} 道</text>
          </view>
        </view>

        <view class="section-head">
          <text class="h2 kaiti">学习总结</text>
          <text class="small muted">{{ learning?.generated_by === 'llm' ? 'AI 生成' : '规则生成' }}</text>
        </view>
        <view class="card">
          <text class="summary-text">{{ learning?.summary || '还没有学习记录。' }}</text>
          <view v-if="learning?.suggestions.length" class="suggestions">
            <text v-for="(item, index) in learning.suggestions" :key="index" class="suggestion-item">· {{ item }}</text>
          </view>
          <text class="foot-note left">只按真实作答与任务记录生成，不统计页面停留时间。</text>
        </view>

        <view class="section-head">
          <text class="h2 kaiti">辅导摘要</text>
          <text class="small muted">不含完整对话</text>
        </view>
        <view class="card list-card">
          <view v-if="!tutoringSessions.length" class="empty-line">还没有辅导记录，完成拍照/语音辅导后会显示摘要。</view>
          <template v-else>
            <view
              v-for="item in tutoringSessions"
              :key="item.id"
              class="list-row"
              @tap="openTutoringSummary(item.id)"
            >
              <view class="grow">
                <text class="list-title">{{ formatDateTime(item.started_at) }}</text>
                <text class="small muted list-sub">{{ item.summary_excerpt || '暂无摘要' }}</text>
              </view>
              <text class="chev">›</text>
            </view>
          </template>
        </view>

        <view class="section-head">
          <text class="h2 kaiti">错题摘要</text>
          <text class="small muted">仅客观题</text>
        </view>
        <view class="card list-card">
          <view v-if="!wrongQuestions.length" class="empty-line">还没有错题，继续保持。</view>
          <template v-else>
            <view v-for="item in wrongQuestions.slice(0, 3)" :key="item.id" class="list-row">
              <view class="grow">
                <text class="list-title">{{ item.question?.stem || '题目暂不可用' }}</text>
                <text class="small muted list-sub">
                  {{ item.status === 'mastered' ? '已掌握' : '待复习' }} · 复习 {{ item.review_count }} 次
                </text>
              </view>
            </view>
          </template>
        </view>

        <view class="section-head">
          <text class="h2 kaiti">学习记录</text>
          <text class="small muted">最近动态</text>
        </view>
        <view class="card list-card">
          <view v-if="!activities.length" class="empty-line">暂无学习记录。</view>
          <template v-else>
            <view v-for="event in activities.slice(0, 6)" :key="event.ref_type + event.ref_id + event.occurred_at" class="timeline-row">
              <view class="timeline-dot" />
              <view class="grow">
                <text class="list-title">{{ event.summary }}</text>
                <text class="small muted list-sub">{{ formatDateTime(event.occurred_at) }}</text>
              </view>
            </view>
          </template>
        </view>

        <button class="btn btn-ghost btn-block top-gap" @tap="switchTab('feedback')">对内容有疑问？提交反馈</button>
      </template>

      <!-- 计划 -->
      <template v-else-if="tab === 'plan'">
        <view class="card">
          <text class="h2 kaiti">每日任务</text>
          <text class="small muted block-sub">模板修改次日生效；今天已开始的任务不受影响。</text>
          <text v-if="!templateConfigured" class="small muted block-sub">还没有配置过，保存后开始生效。</text>

          <view class="form-row">
            <view class="grow">
              <text class="form-label">基础练习</text>
              <text class="small muted form-sub">口算 · 选择 · 判断 · 竖式</text>
            </view>
            <view class="stepper">
              <button class="step-btn" @tap="adjustCount('practice', -1)">−</button>
              <text class="step-value">{{ planForm.practice_count }}</text>
              <button class="step-btn" @tap="adjustCount('practice', 1)">+</button>
            </view>
          </view>

          <view class="form-row">
            <view class="grow">
              <text class="form-label">错题复习</text>
              <text class="small muted form-sub">从错题本自动组卷</text>
            </view>
            <view class="stepper">
              <button class="step-btn" @tap="adjustCount('review', -1)">−</button>
              <text class="step-value">{{ planForm.review_count }}</text>
              <button class="step-btn" @tap="adjustCount('review', 1)">+</button>
            </view>
          </view>
          <text class="foot-note left">练习 1–20 题；复习 0–20 题。</text>
        </view>

        <view class="card">
          <text class="h2 kaiti">知识点范围</text>
          <view class="kp-check-list">
            <view
              v-for="kp in knowledgePoints"
              :key="kp.id"
              class="kp-check"
              :class="{ checked: planForm.knowledge_point_ids.includes(kp.id) }"
              @tap="toggleKnowledgePoint(kp.id)"
            >
              <view class="check-box" :class="{ on: planForm.knowledge_point_ids.includes(kp.id) }">
                <text v-if="planForm.knowledge_point_ids.includes(kp.id)" class="check-mark">✓</text>
              </view>
              <text class="kp-check-name">{{ kp.name }}</text>
            </view>
          </view>
        </view>

        <button class="btn btn-red btn-block top-gap" :loading="saving" :disabled="saving" @tap="savePlan">
          保存（明天生效）
        </button>
        <button class="btn btn-ghost btn-block top-gap-sm" :loading="rebuilding" :disabled="rebuilding" @tap="rebuildToday">
          重配今日任务
        </button>
        <text class="foot-note">今日任务未开始时才能重配。</text>
      </template>

      <!-- 反馈 -->
      <template v-else-if="tab === 'feedback'">
        <view class="card">
          <text class="h2 kaiti">内容问题反馈</text>
          <text class="small muted block-sub">题目、解析或辅导内容有疑问，告诉管理员处理。</text>

          <text class="form-label top-gap-sm">反馈对象</text>
          <view class="target-row">
            <view
              v-for="item in feedbackTargets"
              :key="item.key"
              class="target-chip"
              :class="{ active: feedbackTarget === item.key }"
              @tap="feedbackTarget = item.key"
            >
              {{ item.label }}
            </view>
          </view>

          <view v-if="feedbackTarget === 'question'" class="field">
            <text class="field-label">选择题目</text>
            <view v-if="!wrongQuestions.length" class="empty-line">还没有可选择的错题，可以先用“其他问题”。</view>
            <picker v-else :range="questionLabels" @change="onQuestionChange">
              <view class="select-like">{{ selectedQuestionLabel }}</view>
            </picker>
          </view>

          <view v-if="feedbackTarget === 'tutoring'" class="field">
            <text class="field-label">选择辅导记录</text>
            <view v-if="!tutoringSessions.length" class="empty-line">还没有辅导记录，可以先用“其他问题”。</view>
            <picker v-else :range="sessionLabels" @change="onSessionChange">
              <view class="select-like">{{ selectedSessionLabel }}</view>
            </picker>
          </view>

          <view class="field">
            <text class="field-label">具体问题</text>
            <textarea
              v-model="feedbackContent"
              class="textarea"
              maxlength="2000"
              placeholder="例如：这道题的解析有点难懂，希望再简单一些。"
            />
          </view>

          <button class="btn btn-red btn-block" :loading="saving" :disabled="saving" @tap="submitFeedback">
            提交反馈
          </button>
          <text class="foot-note">处理结果会回显在下方列表里。</text>
        </view>

        <view class="section-head">
          <text class="h2 kaiti">我的反馈</text>
          <text class="small muted">{{ feedbacks.length }} 条</text>
        </view>
        <view class="card list-card">
          <view v-if="!feedbacks.length" class="empty-line">还没有提交过反馈。</view>
          <template v-else>
            <view v-for="item in feedbacks" :key="item.id" class="feedback-row">
              <view class="spread">
                <text class="chip" :class="item.status === 'processed' ? 'chip-mint' : 'chip-sticky'">
                  {{ item.status === 'processed' ? '已处理' : '待处理' }}
                </text>
                <text class="small muted">{{ formatDateTime(item.created_at) }}</text>
              </view>
              <text class="feedback-content">{{ item.content }}</text>
              <text v-if="item.reply_text" class="feedback-reply">管理员回复：{{ item.reply_text }}</text>
            </view>
          </template>
        </view>
      </template>

      <!-- 设置 -->
      <template v-else>
        <view class="card">
          <text class="h2 kaiti">孩子档案</text>
          <view class="field">
            <text class="field-label">昵称</text>
            <input v-model="childName" class="input" maxlength="50" placeholder="孩子昵称" />
          </view>
          <view class="info-row"><text class="form-label">年级</text><text class="chip">二年级（固定）</text></view>
          <view class="info-row"><text class="form-label">学科</text><text class="chip">数学（固定）</text></view>
          <button class="btn btn-mint btn-sm" :loading="saving" :disabled="saving" @tap="saveChildName">保存昵称</button>
        </view>

        <view class="card">
          <view class="info-row">
            <text class="form-label">监护人同意</text>
            <text class="small muted">
              {{ session.consent?.agreed ? `已同意 · ${session.consent.version}` : '尚未同意' }}
            </text>
          </view>
          <view class="info-row">
            <text class="form-label">家长 PIN</text>
            <text class="small muted">{{ session.account?.pin_set ? '已设置' : '未设置' }}</text>
          </view>
        </view>

        <view class="card">
          <text class="h2 kaiti">{{ session.account?.pin_set ? '修改家长 PIN' : '设置家长 PIN' }}</text>
          <view v-if="session.account?.pin_set" class="field">
            <text class="field-label">原 PIN</text>
            <input v-model="pinForm.old_pin" class="input" type="number" password maxlength="4" placeholder="当前 PIN" />
          </view>
          <view class="field">
            <text class="field-label">新 PIN</text>
            <input v-model="pinForm.new_pin" class="input" type="number" password maxlength="4" placeholder="4 位数字" />
          </view>
          <view class="field">
            <text class="field-label">确认新 PIN</text>
            <input v-model="pinForm.confirm_pin" class="input" type="number" password maxlength="4" placeholder="再输入一次" />
          </view>
          <button class="btn btn-red btn-block" :loading="saving" :disabled="saving" @tap="savePin">
            保存 PIN
          </button>
        </view>

        <view class="card">
          <text class="h2 kaiti">隐私说明</text>
          <text class="small muted doc-text">
            题目图片与语音只用于识别、辅导与错题复习；不会用于广告；不宣称提高考试成绩；AI 只提供辅导，不参与判分与奖励。
          </text>
        </view>

        <button class="btn btn-ghost btn-block top-gap" @tap="backToStudent">回到学生端</button>
      </template>
    </template>

    <view v-if="summaryModal.open" class="modal-mask" @tap="summaryModal.open = false">
      <view class="modal-card" @tap.stop>
        <view class="spread">
          <text class="h3 kaiti">辅导摘要</text>
          <text class="modal-close" @tap="summaryModal.open = false">关闭</text>
        </view>
        <scroll-view scroll-y class="modal-body">
          <text class="small muted">{{ summaryModal.started_at ? formatDateTime(summaryModal.started_at) : '' }}</text>
          <text class="detail-stem">{{ summaryModal.question_excerpt || '未匹配题目' }}</text>
          <text class="small muted">提问方式：{{ summaryModal.ask_types.length ? summaryModal.ask_types.join(' / ') : '暂无' }}</text>
          <view v-if="summaryModal.hint_steps.length" class="hint-list">
            <view v-for="step in summaryModal.hint_steps" :key="step.step_no" class="hint-row">
              <text class="hint-no">第 {{ step.step_no }} 步</text>
              <text class="small hint-text">{{ step.summary || '暂无摘要' }}</text>
            </view>
          </view>
          <text v-if="summaryModal.is_degraded" class="small muted">本次使用了基础解析。</text>
        </scroll-view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import {
  api,
  type ActivityEvent,
  type FeedbackItem,
  type KnowledgePerformance,
  type KnowledgePoint,
  type LearningSummary,
  type ParentTutoringSummary,
  type StatsOverview,
  type TaskTemplate,
  type TutoringSessionSummary,
  type WrongQuestionSummary,
} from '../../services/api'
import {
  ApiError,
  clearParentToken,
  getParentToken,
  isApiCode,
} from '../../services/request'
import { currentChild, ensureSession, refreshMe, session } from '../../stores/session'
import { formatDateTime, toast, toastError } from '../../utils/format'

type TabKey = 'overview' | 'plan' | 'feedback' | 'settings'
type WindowKey = '7d' | '30d' | 'all'
type FeedbackTarget = 'question' | 'tutoring' | 'other'

const tabs: Array<{ key: TabKey; label: string }> = [
  { key: 'overview', label: '概览' },
  { key: 'plan', label: '计划' },
  { key: 'feedback', label: '反馈' },
  { key: 'settings', label: '设置' },
]
const windowOptions: Array<{ key: WindowKey; label: string }> = [
  { key: '7d', label: '近 7 天' },
  { key: '30d', label: '近 30 天' },
  { key: 'all', label: '全部' },
]
const feedbackTargets: Array<{ key: FeedbackTarget; label: string }> = [
  { key: 'question', label: '题目' },
  { key: 'tutoring', label: '辅导' },
  { key: 'other', label: '其他' },
]

const tab = ref<TabKey>('overview')
const windowKey = ref<WindowKey>('7d')
const loading = ref(true)
const saving = ref(false)
const rebuilding = ref(false)

const overview = ref<StatsOverview | null>(null)
const knowledgeRows = ref<KnowledgePerformance[]>([])
const learning = ref<LearningSummary | null>(null)
const tutoringSessions = ref<TutoringSessionSummary[]>([])
const wrongQuestions = ref<WrongQuestionSummary[]>([])
const activities = ref<ActivityEvent[]>([])

const knowledgePoints = ref<KnowledgePoint[]>([])
const planForm = reactive({
  practice_count: 4,
  review_count: 1,
  knowledge_point_ids: [] as string[],
})
const templateConfigured = ref(false)

const feedbackTarget = ref<FeedbackTarget>('other')
const feedbackContent = ref('')
const feedbacks = ref<FeedbackItem[]>([])
const selectedQuestionIndex = ref(0)
const selectedSessionIndex = ref(0)

const childName = ref('')
const pinForm = reactive({ old_pin: '', new_pin: '', confirm_pin: '' })

const summaryModal = reactive({
  open: false,
  started_at: '',
  question_excerpt: '',
  ask_types: [] as string[],
  hint_steps: [] as Array<{ step_no: number; summary: string | null }>,
  is_degraded: false,
})

const child = computed(() => currentChild())
const windowLabel = computed(
  () => windowOptions.find((item) => item.key === windowKey.value)?.label || '',
)
const taskPercent = computed(() =>
  Math.round((overview.value?.task_completion.rate || 0) * 100),
)
const firstPercent = computed(() =>
  Math.round((overview.value?.accuracy.first_rate || 0) * 100),
)
const finalPercent = computed(() =>
  Math.round((overview.value?.accuracy.final_rate || 0) * 100),
)
const questionLabels = computed(() =>
  wrongQuestions.value.map(
    (item) => item.question?.stem || `错题 ${item.id}`,
  ),
)
const sessionLabels = computed(() =>
  tutoringSessions.value.map(
    (item) => `${formatDateTime(item.started_at)} ${item.summary_excerpt || ''}`.trim(),
  ),
)
const selectedQuestionLabel = computed(
  () => questionLabels.value[selectedQuestionIndex.value] || '请选择题目',
)
const selectedSessionLabel = computed(
  () => sessionLabels.value[selectedSessionIndex.value] || '请选择辅导记录',
)

function percentText(rate: number): string {
  return `${Math.round(rate * 100)}%`
}

function handleError(error: unknown) {
  if (
    error instanceof ApiError &&
    (error.status === 401 || error.code === 'UNAUTHENTICATED' || error.code === 'FORBIDDEN')
  ) {
    clearParentToken()
    toast('家长模式已过期，请重新输入 PIN')
    uni.redirectTo({ url: '/pages/parent/pin' })
    return
  }
  toastError(error)
}

function ensureParentToken(): boolean {
  if (!getParentToken()) {
    uni.redirectTo({ url: '/pages/parent/pin' })
    return false
  }
  return true
}

async function loadOverview() {
  const current = child.value
  if (!current) return
  const [overviewData, kpData, summaryData, sessionData, wrongData, activityData] =
    await Promise.all([
      api.parentStatsOverview(current.id, windowKey.value),
      api.parentKnowledgePerformance(current.id, windowKey.value),
      api.parentLearningSummary(current.id, windowKey.value),
      api.parentTutoringSessions(current.id),
      api.parentWrongQuestions(current.id),
      api.parentActivity(current.id, { page_size: 10 }),
    ])
  overview.value = overviewData
  knowledgeRows.value = kpData.items
  learning.value = summaryData
  tutoringSessions.value = sessionData.items
  wrongQuestions.value = wrongData.items
  activities.value = activityData.items
}

async function loadPlan() {
  const current = child.value
  if (!current) return
  const kpData = await api.parentKnowledgePoints()
  knowledgePoints.value = kpData.items
  try {
    const data = await api.parentTaskTemplate(current.id)
    templateConfigured.value = true
    planForm.practice_count = data.practice_count
    planForm.review_count = data.review_count
    planForm.knowledge_point_ids = data.knowledge_point_ids
  } catch (error) {
    if (isApiCode(error, 'TASK_TEMPLATE_REQUIRED')) {
      templateConfigured.value = false
      planForm.practice_count = 4
      planForm.review_count = 1
      planForm.knowledge_point_ids = kpData.items.map((item) => item.id)
    } else {
      throw error
    }
  }
}

async function loadFeedback() {
  const current = child.value
  if (!current) return
  const [feedbackData, sessionData, wrongData] = await Promise.all([
    api.parentFeedbackList(current.id),
    api.parentTutoringSessions(current.id),
    api.parentWrongQuestions(current.id),
  ])
  feedbacks.value = feedbackData.items
  tutoringSessions.value = sessionData.items
  wrongQuestions.value = wrongData.items
  selectedQuestionIndex.value = 0
  selectedSessionIndex.value = 0
}

async function loadTab() {
  if (!ensureParentToken()) return
  loading.value = true
  try {
    await ensureSession()
    if (tab.value === 'overview') {
      await loadOverview()
    } else if (tab.value === 'plan') {
      await loadPlan()
    } else if (tab.value === 'feedback') {
      await loadFeedback()
    } else {
      childName.value = child.value?.nickname || ''
    }
  } catch (error) {
    handleError(error)
  } finally {
    loading.value = false
  }
}

function switchTab(next: TabKey) {
  if (tab.value === next) return
  tab.value = next
  loadTab()
}

function changeWindow(next: WindowKey) {
  if (windowKey.value === next) return
  windowKey.value = next
  loadTab()
}

function adjustCount(field: 'practice' | 'review', delta: number) {
  if (field === 'practice') {
    planForm.practice_count = Math.min(20, Math.max(1, planForm.practice_count + delta))
  } else {
    planForm.review_count = Math.min(20, Math.max(0, planForm.review_count + delta))
  }
}

function toggleKnowledgePoint(id: string) {
  const index = planForm.knowledge_point_ids.indexOf(id)
  if (index >= 0) {
    planForm.knowledge_point_ids.splice(index, 1)
  } else {
    planForm.knowledge_point_ids.push(id)
  }
}

async function savePlan() {
  const current = child.value
  if (!current || saving.value) return
  if (!planForm.knowledge_point_ids.length) {
    toast('至少选择一个知识点')
    return
  }
  saving.value = true
  try {
    const data = await api.saveParentTaskTemplate(current.id, {
      practice_count: planForm.practice_count,
      review_count: planForm.review_count,
      knowledge_point_ids: planForm.knowledge_point_ids,
    })
    templateConfigured.value = true
    planForm.knowledge_point_ids = data.knowledge_point_ids
    toast('已保存，明天生效', 'success')
  } catch (error) {
    handleError(error)
  } finally {
    saving.value = false
  }
}

async function rebuildToday() {
  const current = child.value
  if (!current || rebuilding.value) return
  rebuilding.value = true
  try {
    await api.rebuildToday(current.id)
    toast('今日任务已重配', 'success')
  } catch (error) {
    handleError(error)
  } finally {
    rebuilding.value = false
  }
}

function onQuestionChange(event: { detail: { value: string } }) {
  selectedQuestionIndex.value = Number(event.detail.value)
}

function onSessionChange(event: { detail: { value: string } }) {
  selectedSessionIndex.value = Number(event.detail.value)
}

async function submitFeedback() {
  const current = child.value
  if (!current || saving.value) return
  const content = feedbackContent.value.trim()
  if (!content) {
    toast('请填写具体问题')
    return
  }

  const payload: {
    target_type: FeedbackTarget
    content: string
    question_id?: number
    tutoring_session_id?: number
  } = { target_type: feedbackTarget.value, content }
  if (feedbackTarget.value === 'question') {
    const wrong = wrongQuestions.value[selectedQuestionIndex.value]
    if (!wrong || !wrong.question) {
      toast('请选择题目')
      return
    }
    payload.question_id = Number(wrong.question.id)
  } else if (feedbackTarget.value === 'tutoring') {
    const sessionItem = tutoringSessions.value[selectedSessionIndex.value]
    if (!sessionItem) {
      toast('请选择辅导记录')
      return
    }
    payload.tutoring_session_id = Number(sessionItem.id)
  }

  saving.value = true
  try {
    await api.parentCreateFeedback(current.id, payload)
    feedbackContent.value = ''
    toast('反馈已提交', 'success')
    await loadFeedback()
  } catch (error) {
    handleError(error)
  } finally {
    saving.value = false
  }
}

async function openTutoringSummary(sessionId: string) {
  const current = child.value
  if (!current) return
  try {
    const detail: ParentTutoringSummary = await api.parentTutoringSummary(current.id, sessionId)
    summaryModal.open = true
    summaryModal.started_at = detail.started_at
    summaryModal.question_excerpt = detail.question_excerpt || ''
    summaryModal.ask_types = detail.ask_types
    summaryModal.hint_steps = detail.hint_steps
    summaryModal.is_degraded = detail.is_degraded
  } catch (error) {
    handleError(error)
  }
}

async function saveChildName() {
  const current = child.value
  if (!current || saving.value) return
  const nickname = childName.value.trim()
  if (!nickname) {
    toast('请输入孩子昵称')
    return
  }
  saving.value = true
  try {
    await api.updateChild(current.id, nickname)
    await refreshMe()
    toast('昵称已更新', 'success')
  } catch (error) {
    handleError(error)
  } finally {
    saving.value = false
  }
}

async function savePin() {
  if (saving.value) return
  if (pinForm.new_pin.length !== 4) {
    toast('新 PIN 需要 4 位数字')
    return
  }
  if (pinForm.new_pin !== pinForm.confirm_pin) {
    toast('两次输入的新 PIN 不一致')
    return
  }
  if (session.account?.pin_set && pinForm.old_pin.length !== 4) {
    toast('请输入原 PIN')
    return
  }
  saving.value = true
  try {
    await api.setParentPin(pinForm.new_pin, pinForm.old_pin || undefined)
    if (session.account) {
      session.account.pin_set = true
    }
    pinForm.old_pin = ''
    pinForm.new_pin = ''
    pinForm.confirm_pin = ''
    toast('PIN 已保存', 'success')
  } catch (error) {
    handleError(error)
  } finally {
    saving.value = false
  }
}

function backToStudent() {
  clearParentToken()
  uni.switchTab({ url: '/pages/me/me' })
}

onShow(() => {
  if (!ensureParentToken()) return
  loadTab()
})
</script>

<style scoped>
.parent-page {
  padding-bottom: 60rpx;
}
.parent-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin: 4rpx 4rpx 18rpx;
}
.parent-sub {
  display: block;
  margin-top: 6rpx;
}
.parent-tabs {
  display: flex;
  gap: 10rpx;
  padding: 8rpx;
  background: var(--paper-2);
  border: 2rpx solid var(--line);
  border-radius: 999rpx;
  margin-bottom: 20rpx;
}
.ptab {
  flex: 1;
  text-align: center;
  padding: 14rpx 0;
  border-radius: 999rpx;
  font-size: 26rpx;
  font-weight: 700;
  color: var(--pencil);
}
.ptab.active {
  background: var(--red);
  color: #fff;
}
.loading-card {
  display: flex;
  justify-content: center;
  padding: 60rpx 28rpx;
}
.window-row {
  display: flex;
  gap: 12rpx;
  margin-bottom: 16rpx;
}
.wchip {
  padding: 8rpx 22rpx;
  border-radius: 999rpx;
  background: var(--paper-2);
  border: 2rpx solid var(--line);
  font-size: 24rpx;
  color: var(--pencil);
}
.wchip.active {
  background: var(--sticky-soft);
  border-color: var(--sticky);
  color: #7a5a12;
  font-weight: 700;
}
.task-card {
  padding: 30rpx;
}
.block-sub {
  display: block;
  margin-top: 6rpx;
}
.big-rate {
  font-size: 64rpx;
  font-weight: 900;
  color: var(--red);
  line-height: 1;
}
.big-unit {
  font-size: 28rpx;
  font-weight: 600;
}
.task-bar {
  margin-top: 20rpx;
}
.task-foot {
  margin-top: 14rpx;
}
.stat-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14rpx;
  margin-top: 16rpx;
}
.stat-card {
  background: var(--paper-2);
  border: 2rpx solid var(--line);
  border-radius: 24rpx;
  padding: 20rpx;
}
.s-k {
  display: block;
  font-size: 22rpx;
  color: var(--pencil);
}
.s-v {
  display: block;
  margin-top: 6rpx;
  font-size: 42rpx;
  font-weight: 900;
}
.s-unit {
  font-size: 21rpx;
  font-weight: 500;
  color: var(--pencil);
  margin-left: 4rpx;
}
.s-sub {
  display: block;
  margin-top: 4rpx;
  font-size: 21rpx;
  color: var(--pencil);
}
.kp-list {
  padding: 22rpx 26rpx;
}
.kp-row {
  padding: 14rpx 0;
  border-bottom: 2rpx dashed var(--line);
}
.kp-row:last-child {
  border-bottom: none;
}
.kp-name {
  font-size: 27rpx;
  font-weight: 700;
}
.kp-bar {
  height: 12rpx;
  margin-top: 10rpx;
}
.kp-sub {
  display: block;
  margin-top: 6rpx;
}
.empty-line {
  padding: 14rpx 0;
  font-size: 24rpx;
  color: var(--pencil);
}
.list-card {
  padding: 10rpx 24rpx;
}
.list-row {
  display: flex;
  align-items: center;
  gap: 12rpx;
  padding: 18rpx 0;
  border-bottom: 2rpx dashed var(--line);
}
.list-row:last-child {
  border-bottom: none;
}
.list-title {
  display: block;
  font-size: 26rpx;
  font-weight: 700;
}
.list-sub {
  display: block;
  margin-top: 4rpx;
  line-height: 1.5;
}
.chev {
  font-size: 34rpx;
  color: var(--pencil);
}
.summary-text {
  display: block;
  font-size: 28rpx;
  line-height: 1.8;
  color: var(--ink-2);
}
.suggestions {
  margin-top: 14rpx;
}
.suggestion-item {
  display: block;
  font-size: 24rpx;
  color: var(--ink-2);
  line-height: 1.7;
}
.foot-note.left {
  text-align: left;
  margin-top: 14rpx;
}
.timeline-row {
  display: flex;
  gap: 14rpx;
  padding: 16rpx 0;
  border-bottom: 2rpx dashed var(--line);
}
.timeline-row:last-child {
  border-bottom: none;
}
.timeline-dot {
  width: 16rpx;
  height: 16rpx;
  border-radius: 50%;
  background: var(--mint);
  margin-top: 10rpx;
  flex: none;
}
.top-gap {
  margin-top: 22rpx;
}
.top-gap-sm {
  margin-top: 12rpx;
}
.form-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 18rpx 0;
  border-bottom: 2rpx dashed var(--line);
}
.form-row:last-child {
  border-bottom: none;
}
.form-label {
  display: block;
  font-size: 25rpx;
  font-weight: 700;
}
.form-sub {
  display: block;
  margin-top: 4rpx;
}
.stepper {
  display: flex;
  align-items: center;
  gap: 14rpx;
}
.step-btn {
  width: 54rpx;
  height: 54rpx;
  border-radius: 18rpx;
  background: var(--paper);
  border: 2rpx solid var(--line-strong);
  font-size: 30rpx;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
}
.step-value {
  min-width: 44rpx;
  text-align: center;
  font-size: 30rpx;
  font-weight: 800;
}
.kp-check-list {
  margin-top: 14rpx;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}
.kp-check {
  display: flex;
  align-items: center;
  gap: 14rpx;
  padding: 16rpx 0;
}
.check-box {
  width: 36rpx;
  height: 36rpx;
  border-radius: 10rpx;
  border: 2rpx solid var(--line-strong);
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--paper);
}
.check-box.on {
  background: var(--mint);
  border-color: var(--mint);
}
.check-mark {
  color: #fff;
  font-size: 22rpx;
  font-weight: 800;
}
.kp-check-name {
  font-size: 26rpx;
}
.target-row {
  display: flex;
  gap: 12rpx;
  margin: 10rpx 0 18rpx;
}
.target-chip {
  padding: 10rpx 26rpx;
  border-radius: 999rpx;
  border: 2rpx solid var(--line);
  background: var(--paper);
  font-size: 24rpx;
  color: var(--pencil);
}
.target-chip.active {
  background: var(--red-soft);
  border-color: var(--red);
  color: var(--red-deep);
  font-weight: 700;
}
.select-like {
  height: 78rpx;
  padding: 0 22rpx;
  display: flex;
  align-items: center;
  background: var(--paper);
  border: 2rpx solid var(--line-strong);
  border-radius: 18rpx;
  font-size: 26rpx;
}
.feedback-row {
  padding: 18rpx 0;
  border-bottom: 2rpx dashed var(--line);
}
.feedback-row:last-child {
  border-bottom: none;
}
.feedback-content {
  display: block;
  margin-top: 10rpx;
  font-size: 26rpx;
  line-height: 1.6;
}
.feedback-reply {
  display: block;
  margin-top: 8rpx;
  padding: 12rpx 16rpx;
  background: var(--mint-soft);
  border-radius: 14rpx;
  font-size: 24rpx;
  color: var(--mint-deep);
  line-height: 1.6;
}
.info-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14rpx 0;
  border-bottom: 2rpx dashed var(--line);
}
.info-row:last-child {
  border-bottom: none;
}
.doc-text {
  display: block;
  margin-top: 10rpx;
  line-height: 1.8;
}
.detail-stem {
  display: block;
  margin: 16rpx 0 10rpx;
  font-size: 28rpx;
  font-weight: 700;
  line-height: 1.6;
}
.hint-list {
  margin-top: 14rpx;
}
.hint-row {
  padding: 12rpx 0;
  border-bottom: 2rpx dashed var(--line);
}
.hint-no {
  display: block;
  font-size: 24rpx;
  font-weight: 700;
  color: var(--mint-deep);
}
.hint-text {
  display: block;
  margin-top: 4rpx;
  line-height: 1.6;
}
</style>

<template>
  <view class="page home">
    <view class="topline">
      <text class="date-line">{{ todayText() }} · 二年级数学</text>
      <view class="points-pill">
        <text class="star">★</text>
        <text>{{ progress?.points_balance ?? 0 }}</text>
        <text class="unit">积分</text>
      </view>
    </view>

    <view v-if="loading" class="card loading-card">
      <text class="muted">正在加载今天的任务…</text>
    </view>

    <template v-else-if="needsSetup">
      <view class="card setup-card">
        <text class="h2 kaiti">先请家长完成首次设置</text>
        <text class="small muted setup-sub">设置孩子昵称，并同意监护人条款后，就可以开始学习。</text>

        <view v-if="!currentChild()" class="field">
          <text class="field-label">孩子昵称</text>
          <input v-model="setupName" class="input" maxlength="50" placeholder="例如：乐乐" />
        </view>

        <view v-if="!session.consent?.agreed" class="consent-row" @tap="setupAgree = !setupAgree">
          <view class="checkbox" :class="{ on: setupAgree }">
            <text v-if="setupAgree" class="check-mark">✓</text>
          </view>
          <text class="small consent-text">
            我是孩子的监护人，已阅读并同意《监护人同意与隐私说明》
          </text>
        </view>

        <button class="btn btn-red btn-block" :loading="saving" :disabled="saving" @tap="doSetup">
          开始使用
        </button>
        <text class="foot-note">同意记录会保存版本与时间，题目图片与语音仅用于学习演示。</text>
      </view>
    </template>

    <template v-else>
      <view class="greet">
        <text class="h1 kaiti">{{ child?.nickname || '同学' }}，今天也一起加油</text>
        <text class="greet-sub">完成一点，{{ petName }}就长大一点。</text>
      </view>

      <view class="card task-hero">
        <view class="spread">
          <text class="stamp">今日任务</text>
          <text class="small muted">预计 {{ task?.estimated_minutes || 0 }} 分钟（仅参考）</text>
        </view>

        <view class="ring-row">
          <view class="big-num">
            {{ task?.completed_count || 0 }}
            <text class="big-total">/{{ task?.total_count || 0 }}</text>
          </view>
          <view class="grow ring-info">
            <text class="ring-title">{{ taskTitle }}</text>
            <view class="bar"><view class="bar-inner" :style="{ width: taskPercent + '%' }"></view></view>
            <text class="small muted">
              练习 {{ task?.practice_count || 0 }} 题 · 复习 {{ task?.review_count || 0 }} 题
            </text>
          </view>
        </view>

        <view v-if="templateMissing" class="template-missing">
          <text class="small">家长还没有配置每日任务，配置后就能开始。</text>
        </view>

        <view v-else class="task-lines">
          <view class="task-line" @tap="goPractice('practice')">
            <view class="tl-ic">＋</view>
            <view class="grow">
              <text class="tl-title">基础练习</text>
              <text class="tl-sub">口算 · 选择 · 判断 · 竖式</text>
            </view>
            <text class="tl-action">{{ practiceDone ? '再做一次' : '开始' }}</text>
          </view>
          <view class="task-line" @tap="goPractice('review')">
            <view class="tl-ic red">↻</view>
            <view class="grow">
              <text class="tl-title">错题复习</text>
              <text class="tl-sub">
                {{ task?.review_count ? '原题重做，答对一次就掌握' : '今天没有复习题' }}
              </text>
            </view>
            <text class="tl-action ghost">{{ task?.review_count ? '去复习' : '暂无' }}</text>
          </view>
        </view>
      </view>

      <view v-if="task && task.status === 'completed'" class="card reward-card">
        <view class="spread">
          <text class="h3 kaiti">任务完成，奖励待领取</text>
          <text class="chip chip-mint">已完成</text>
        </view>
        <view class="reward-row">
          <view class="reward-cell">
            <text class="reward-k">基础奖励</text>
            <text class="reward-v">完成即得</text>
            <button
              class="btn btn-sm"
              :class="task.base_reward_status === 'claimed' ? 'btn-ghost' : 'btn-red'"
              :disabled="task.base_reward_status !== 'claimable'"
              @tap="claim('basic')"
            >
              {{ rewardButtonText(task.base_reward_status) }}
            </button>
          </view>
          <view class="reward-cell">
            <text class="reward-k">额外奖励</text>
            <text class="reward-v">按首答正确率</text>
            <button
              class="btn btn-sm"
              :class="task.extra_reward_status === 'claimed' ? 'btn-ghost' : 'btn-mint'"
              :disabled="task.extra_reward_status !== 'claimable'"
              @tap="claim('extra')"
            >
              {{ rewardButtonText(task.extra_reward_status) }}
            </button>
          </view>
        </view>
        <text class="small muted reward-note">奖励手动领取，重复点击不会重复发放。</text>
      </view>

      <view class="photo-cta" @tap="goTutoring">
        <view class="pc-cam">◉</view>
        <view class="grow">
          <text class="pc-title">拍照问{{ petName }}</text>
          <text class="pc-sub">拍一道题，先确认，再一步步讲</text>
        </view>
        <text class="pc-arrow">›</text>
      </view>

      <view class="section-head">
        <text class="h2 kaiti">知识小卡片</text>
        <text class="small muted">按知识点看一看</text>
      </view>
      <scroll-view scroll-x class="kp-strip" :show-scrollbar="false">
        <view
          v-for="kp in knowledgePoints"
          :key="kp.id"
          class="kp-card"
          @tap="openMaterial(kp)"
        >
          <text class="kp-symbol">{{ kpSymbol(kp.code) }}</text>
          <text class="kp-name">{{ kp.name }}</text>
          <text class="kp-sub">{{ kp.description || '点开看看' }}</text>
        </view>
      </scroll-view>

      <view class="pet-strip" @tap="goPet">
        <PetAvatar size="sm" :stage="progress?.pet_stage || 1" />
        <view class="grow bubble">
          <text class="bubble-main">{{ petBubble }}</text>
          <text class="small muted">{{ petName }}在等你一起学习</text>
        </view>
        <text class="btn btn-sm btn-soft">去看看</text>
      </view>

      <text class="foot-note">完成全部任务才能领取基础奖励，答错也没关系。</text>
    </template>

    <view v-if="materialModal.open" class="modal-mask" @tap="materialModal.open = false">
      <view class="modal-card" @tap.stop>
        <view class="spread">
          <text class="h3 kaiti">{{ materialModal.title }}</text>
          <text class="modal-close" @tap="materialModal.open = false">关闭</text>
        </view>
        <scroll-view scroll-y class="modal-body">
          <text v-if="materialModal.loading" class="muted">正在打开资料…</text>
          <text v-else class="material-text">{{ materialModal.content }}</text>
        </scroll-view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import PetAvatar from '../../components/PetAvatar.vue'
import {
  api,
  type KnowledgePoint,
  type Progress,
  type TodayTask,
} from '../../services/api'
import { isApiCode } from '../../services/request'
import {
  agreeConsent,
  currentChild,
  ensureSession,
  session,
  setupChild,
} from '../../stores/session'
import {
  STAGE_NAMES,
  newIdempotencyKey,
  percent,
  toast,
  toastError,
  todayText,
} from '../../utils/format'

const loading = ref(true)
const saving = ref(false)
const task = ref<TodayTask | null>(null)
const progress = ref<Progress | null>(null)
const knowledgePoints = ref<KnowledgePoint[]>([])
const setupName = ref('')
const setupAgree = ref(false)
const templateMissing = ref(false)

const materialModal = reactive({
  open: false,
  title: '',
  content: '',
  loading: false,
})

const child = computed(() => currentChild())
const petName = computed(() => progress.value?.pet_name || '宠物')
const needsSetup = computed(() => !child.value || !session.consent?.agreed)
const taskPercent = computed(() =>
  task.value ? percent(task.value.completed_count, task.value.total_count) : 0,
)
const practiceDone = computed(() => {
  if (!task.value) return false
  const practice = task.value.items.filter((item) => item.item_type === 'practice')
  return practice.length > 0 && practice.every((item) => item.status !== 'pending')
})
const taskTitle = computed(() => {
  if (!task.value) return templateMissing.value ? '等家长配置任务' : '今天还没有任务'
  if (task.value.status === 'completed') return '今天的任务完成啦'
  if (task.value.status === 'in_progress') return '继续加油，快完成了'
  return '先把练习做完吧'
})
const petBubble = computed(() => {
  if (!progress.value?.pet_stage) return '还没有领养宠物'
  return `${petName.value}已经到${STAGE_NAMES[progress.value.pet_stage] || '成长期'}啦`
})

async function loadAll() {
  loading.value = true
  templateMissing.value = false
  try {
    await ensureSession()
    const current = currentChild()
    if (!current) {
      knowledgePoints.value = []
      task.value = null
      return
    }

    const [progressData, kpData] = await Promise.all([
      api.progress(current.id),
      api.knowledgePoints(),
    ])
    progress.value = progressData
    knowledgePoints.value = kpData.items

    try {
      const opened = await api.openToday(current.id)
      task.value = opened.task
    } catch (error) {
      task.value = null
      if (isApiCode(error, 'TASK_TEMPLATE_REQUIRED')) {
        templateMissing.value = true
      } else {
        toastError(error)
      }
    }
  } catch (error) {
    toastError(error)
  } finally {
    loading.value = false
  }
}

async function doSetup() {
  if (saving.value) return
  const current = currentChild()
  if (!session.consent?.agreed && !setupAgree.value) {
    toast('请先勾选监护人同意')
    return
  }
  const nickname = setupName.value.trim()
  if (!current && !nickname) {
    toast('请输入孩子昵称')
    return
  }

  saving.value = true
  try {
    if (current) {
      await agreeConsent()
    } else {
      await setupChild(nickname, setupAgree.value || !!session.consent?.agreed)
    }
    await loadAll()
    toast('设置完成', 'success')
  } catch (error) {
    toastError(error)
  } finally {
    saving.value = false
  }
}

function goPractice(type: 'practice' | 'review') {
  if (!task.value) {
    toast(templateMissing.value ? '请先让家长配置任务' : '今天还没有任务')
    return
  }
  if (type === 'review' && !task.value.review_count) {
    toast('今天没有复习题')
    return
  }
  uni.navigateTo({ url: `/pages/practice/practice?type=${type}` })
}

function goPet() {
  uni.switchTab({ url: '/pages/pet/pet' })
}

function rewardButtonText(status: string): string {
  if (status === 'claimed') return '已领取'
  if (status === 'claimable') return '领取'
  return '未达成'
}

async function claim(type: 'basic' | 'extra') {
  const current = currentChild()
  if (!current || !task.value) return
  try {
    const result = await api.claimReward(
      current.id,
      task.value.id,
      type,
      newIdempotencyKey('reward'),
    )
    task.value.base_reward_status = result.task.base_reward_status as TodayTask['base_reward_status']
    task.value.extra_reward_status = result.task.extra_reward_status as TodayTask['extra_reward_status']
    if (progress.value) {
      progress.value.points_balance = result.balance_after
    }
    toast(`积分 +${result.points_granted}`, 'success')
  } catch (error) {
    toastError(error)
  }
}

async function openMaterial(kp: KnowledgePoint) {
  materialModal.open = true
  materialModal.title = kp.name
  materialModal.content = ''
  materialModal.loading = true
  try {
    const data = await api.materials(kp.id)
    materialModal.content = data.items.length
      ? data.items.map((item) => `${item.title}\n${item.content}`).join('\n\n')
      : '资料准备中，先去练习吧。'
  } catch {
    materialModal.content = '资料加载失败，请稍后再试。'
  } finally {
    materialModal.loading = false
  }
}

function kpSymbol(code: string): string {
  const symbols: Record<string, string> = {
    add100: '±',
    mul: '×',
    length: 'cm',
    time: '时',
  }
  return symbols[code] || '学'
}

function goTutoring() {
  uni.navigateTo({ url: '/pages/tutoring/tutoring' })
}

onShow(() => {
  loadAll()
})
</script>

<style scoped>
.home {
  padding-bottom: 40rpx;
}

.loading-card {
  display: flex;
  justify-content: center;
  padding: 60rpx 28rpx;
}

.setup-card {
  margin-top: 10rpx;
}
.setup-sub {
  display: block;
  margin-top: 12rpx;
  line-height: 1.6;
}
.consent-row {
  display: flex;
  align-items: flex-start;
  gap: 14rpx;
  margin: 26rpx 0;
}
.checkbox {
  width: 38rpx;
  height: 38rpx;
  border: 2rpx solid var(--line-strong);
  border-radius: 10rpx;
  background: var(--paper);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
  margin-top: 2rpx;
}
.checkbox.on {
  background: var(--mint);
  border-color: var(--mint);
}
.check-mark {
  color: #fff;
  font-size: 24rpx;
  font-weight: 800;
}
.consent-text {
  line-height: 1.6;
  color: var(--ink-2);
}

.greet {
  margin: 6rpx 4rpx 20rpx;
}
.greet-sub {
  display: block;
  margin-top: 8rpx;
  font-size: 25rpx;
  color: var(--pencil);
}

.task-hero {
  position: relative;
  overflow: hidden;
}
.stamp {
  display: inline-flex;
  padding: 6rpx 18rpx;
  border: 2rpx dashed var(--red);
  color: var(--red-deep);
  border-radius: 10rpx;
  font-size: 23rpx;
  font-weight: 700;
  transform: rotate(-2deg);
}
.ring-row {
  display: flex;
  align-items: center;
  gap: 24rpx;
  margin: 22rpx 0 8rpx;
}
.big-num {
  width: 160rpx;
  font-size: 56rpx;
  font-weight: 900;
  color: var(--ink);
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.big-total {
  font-size: 28rpx;
  color: var(--pencil);
  font-weight: 500;
}
.ring-info {
  display: flex;
  flex-direction: column;
  gap: 10rpx;
}
.ring-title {
  font-size: 28rpx;
  font-weight: 700;
}

.task-lines {
  margin-top: 20rpx;
  border-top: 2rpx dashed var(--line);
}
.task-line {
  display: flex;
  align-items: center;
  gap: 18rpx;
  padding: 20rpx 0;
  border-bottom: 2rpx dashed var(--line);
}
.task-line:last-child {
  border-bottom: none;
}
.tl-ic {
  width: 62rpx;
  height: 62rpx;
  border-radius: 18rpx;
  background: var(--mint-soft);
  color: var(--mint-deep);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 32rpx;
  font-weight: 800;
  flex: none;
}
.tl-ic.red {
  background: var(--red-soft);
  color: var(--red-deep);
}
.tl-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
}
.tl-sub {
  display: block;
  margin-top: 4rpx;
  font-size: 22rpx;
  color: var(--pencil);
}
.tl-action {
  font-size: 25rpx;
  font-weight: 700;
  color: var(--red);
  padding: 8rpx 4rpx;
}
.tl-action.ghost {
  color: var(--pencil);
}

.template-missing {
  margin-top: 18rpx;
  padding: 18rpx 20rpx;
  background: var(--sticky-soft);
  border-radius: 16rpx;
  color: #8a6413;
}

.reward-card {
  margin-top: 20rpx;
}
.reward-row {
  display: flex;
  gap: 18rpx;
  margin-top: 20rpx;
}
.reward-cell {
  flex: 1;
  background: var(--paper);
  border: 2rpx solid var(--line);
  border-radius: 22rpx;
  padding: 20rpx;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8rpx;
}
.reward-k {
  font-size: 23rpx;
  color: var(--pencil);
}
.reward-v {
  font-size: 27rpx;
  font-weight: 700;
}
.reward-cell .btn {
  margin-top: 8rpx;
  width: 100%;
}
.reward-note {
  display: block;
  margin-top: 16rpx;
}

.photo-cta {
  display: flex;
  align-items: center;
  gap: 18rpx;
  margin-top: 20rpx;
  padding: 24rpx;
  border-radius: 28rpx;
  background: var(--red-soft);
  border: 2rpx solid #f3c9c0;
}
.pc-cam {
  width: 70rpx;
  height: 70rpx;
  border-radius: 22rpx;
  background: var(--red);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 30rpx;
  flex: none;
}
.pc-title {
  display: block;
  font-size: 29rpx;
  font-weight: 800;
  color: var(--red-deep);
}
.pc-sub {
  display: block;
  margin-top: 4rpx;
  font-size: 22rpx;
  color: #9b5a4d;
}
.pc-arrow {
  font-size: 40rpx;
  color: var(--red-deep);
}

.kp-strip {
  width: 100%;
  white-space: nowrap;
}
.kp-card {
  display: inline-block;
  vertical-align: top;
  width: 230rpx;
  margin-right: 16rpx;
  padding: 22rpx;
  border-radius: 26rpx;
  background: var(--paper-2);
  border: 2rpx solid var(--line);
  box-shadow: 0 8rpx 18rpx rgba(52, 45, 30, 0.06);
  white-space: normal;
}
.kp-symbol {
  display: inline-flex;
  min-width: 56rpx;
  height: 56rpx;
  padding: 0 12rpx;
  border-radius: 16rpx;
  background: var(--blue-soft);
  color: #3c5d7a;
  align-items: center;
  justify-content: center;
  font-size: 28rpx;
  font-weight: 800;
}
.kp-name {
  display: block;
  margin-top: 14rpx;
  font-size: 27rpx;
  font-weight: 800;
}
.kp-sub {
  display: block;
  margin-top: 6rpx;
  font-size: 21rpx;
  color: var(--pencil);
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.pet-strip {
  display: flex;
  align-items: center;
  gap: 16rpx;
  margin-top: 26rpx;
  padding: 18rpx 22rpx;
  border-radius: 28rpx;
  background: var(--mint-soft);
  border: 2rpx solid #c9e7dc;
}
.bubble {
  display: flex;
  flex-direction: column;
  gap: 4rpx;
}
.bubble-main {
  font-size: 26rpx;
  font-weight: 700;
  color: var(--mint-deep);
}

.material-text {
  display: block;
  white-space: pre-wrap;
  font-size: 28rpx;
  line-height: 1.8;
  color: var(--ink-2);
}
</style>

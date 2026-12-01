<template>
  <view class="page practice">
    <view v-if="loading" class="card loading-card">
      <text class="muted">正在准备题目…</text>
    </view>

    <template v-else>
      <view v-if="!items.length" class="card empty-card">
        <text class="h2 kaiti">
          {{ type === 'review' ? '今天没有复习题' : '今天没有练习任务' }}
        </text>
        <text class="small muted empty-sub">
          {{
            type === 'review'
              ? '首答错误会自动进入复习，明天再来看看。'
              : '请让家长配置每日任务，或等待题库补充。'
          }}
        </text>
        <view class="empty-actions">
          <button class="btn btn-ghost" @tap="switchType">
            {{ type === 'review' ? '去做练习' : '去复习' }}
          </button>
          <button class="btn btn-red" @tap="goHome">回首页</button>
        </view>
      </view>

      <template v-else-if="finished">
        <view class="result-head">
          <text class="h1 kaiti">{{ resultTitle }}</text>
          <text class="result-sub">{{ resultSub }}</text>
        </view>

        <view class="card result-card">
          <view class="spread">
            <view>
              <text class="result-num">
                {{ task?.completed_count || 0 }}
                <text class="result-total">/{{ task?.total_count || 0 }}</text>
              </text>
              <view class="result-label"><text class="small muted">今日任务完成</text></view>
            </view>
            <text
              class="chip"
              :class="task?.status === 'completed' ? 'chip-mint' : 'chip-sticky'"
            >
              {{ taskStatusText }}
            </text>
          </view>
          <view class="bar result-bar"><view class="bar-inner" :style="{ width: taskPercent + '%' }"></view></view>

          <view v-if="task?.status === 'completed'" class="reward-box">
            <text class="h3 kaiti">奖励领取</text>
            <view class="reward-row">
              <button
                class="btn btn-sm"
                :class="task.base_reward_status === 'claimed' ? 'btn-ghost' : 'btn-red'"
                :disabled="task.base_reward_status !== 'claimable'"
                @tap="claim('basic')"
              >
                {{ rewardText(task.base_reward_status) }}基础奖励
              </button>
              <button
                class="btn btn-sm"
                :class="task.extra_reward_status === 'claimed' ? 'btn-ghost' : 'btn-mint'"
                :disabled="task.extra_reward_status !== 'claimable'"
                @tap="claim('extra')"
              >
                {{ rewardText(task.extra_reward_status) }}额外奖励
              </button>
            </view>
            <text class="small muted">重复领取会被拦截。</text>
          </view>
          <view v-else class="not-complete">
            <text class="small">还有任务没完成；答错也计入完成，继续去练一练吧。</text>
          </view>
        </view>

        <view class="result-actions">
          <button class="btn btn-ghost" @tap="retryAll">再练一遍</button>
          <button class="btn btn-ghost" @tap="switchType">
            {{ type === 'review' ? '去做练习' : '去复习' }}
          </button>
          <button class="btn btn-red" @tap="goHome">回首页</button>
        </view>
      </template>

      <template v-else>
        <view class="practice-head">
          <view class="row">
            <text class="chip chip-red">{{ typeLabel }}</text>
            <text class="small muted index-text">第 {{ currentIndex + 1 }} / {{ items.length }} 题</text>
          </view>
          <text class="small muted">{{ questionTypeLabel }}</text>
        </view>

        <view class="dots">
          <view
            v-for="(item, idx) in items"
            :key="item.id"
            class="dot"
            :class="{ done: item.status !== 'pending', current: idx === currentIndex }"
          />
        </view>

        <view class="card qcard">
          <view v-if="current?.question?.is_parent_pending" class="pending-box">
            <view class="row pending-head">
              <text class="chip chip-sticky">{{ petName }}出的</text>
              <text class="chip">待审核</text>
            </view>
            <text class="pending-text">
              暂时不能问{{ petName }}，先自己做；提交后会正常判分。
            </text>
          </view>
          <text class="q-stem">{{ current?.question?.stem || '题目暂时不可用' }}</text>
          <text
            v-if="current?.question?.question_type === 'vertical'"
            class="small muted q-hint"
          >
            只填最终计算结果
          </text>

          <view v-if="current?.question?.question_type === 'choice'" class="options">
            <view
              v-for="entry in optionEntries"
              :key="entry[0]"
              class="option"
              :class="{ selected: choice === entry[0] }"
              @tap="choice = entry[0]"
            >
              <text class="opt-key">{{ entry[0] }}</text>
              <text class="opt-text">{{ entry[1] }}</text>
            </view>
          </view>

          <view v-else-if="current?.question?.question_type === 'judge'" class="judge-row">
            <view
              class="judge-btn"
              :class="{ selected: judgeValue === 'true' }"
              @tap="judgeValue = 'true'"
            >
              对
            </view>
            <view
              class="judge-btn wrong"
              :class="{ selected: judgeValue === 'false' }"
              @tap="judgeValue = 'false'"
            >
              错
            </view>
          </view>

          <view v-else class="answer-area">
            <input
              v-model="answerText"
              class="answer-input"
              :placeholder="answerPlaceholder"
              confirm-type="done"
            />
          </view>
        </view>

        <view
          v-if="feedback"
          class="card feedback"
          :class="feedback.is_correct ? 'ok' : 'bad'"
        >
          <view class="spread">
            <text class="feedback-title">{{ feedback.is_correct ? '答对啦' : '再想想' }}</text>
            <text class="chip" :class="feedback.is_correct ? 'chip-mint' : 'chip-red'">
              {{ feedback.is_correct ? '正确' : '错误' }}
            </text>
          </view>
          <text class="feedback-line">
            正确答案：<text class="strong">{{
              formatAnswer(
                feedback.correct_answer,
                current?.question?.question_type,
                current?.question?.options,
              )
            }}</text>
          </text>
          <text class="feedback-expl">{{ feedback.explanation }}</text>
          <text
            v-if="feedback.wrong_question && feedback.wrong_question.status === 'mastered'"
            class="small mint-text"
          >
            这道错题已标记为掌握。
          </text>
          <text v-else-if="feedback.wrong_question" class="small red-text">
            已加入错题本，稍后可以复习。
          </text>
        </view>

        <view class="quiz-foot">
          <button
            v-if="!feedback"
            class="btn btn-red btn-block"
            :loading="submitting"
            :disabled="submitting || !canSubmit"
            @tap="submit"
          >
            提交答案
          </button>
          <button v-else class="btn btn-red btn-block" @tap="next">
            {{ isLast ? '查看结果' : '下一题' }}
          </button>
        </view>
        <text class="foot-note">提交后会立即判分，答错也没关系，改对就好。</text>
      </template>
    </template>
  </view>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { api, type SubmitResult, type TaskItem, type TodayTask } from '../../services/api'
import { isApiCode } from '../../services/request'
import { currentChild, ensureSession } from '../../stores/session'
import {
  QUESTION_LABELS,
  TYPE_LABELS,
  formatAnswer,
  newIdempotencyKey,
  percent,
  toast,
  toastError,
} from '../../utils/format'

const type = ref<'practice' | 'review'>('practice')
const task = ref<TodayTask | null>(null)
const loading = ref(true)
const submitting = ref(false)
const currentIndex = ref(0)
const finished = ref(false)
const answerText = ref('')
const choice = ref('')
const judgeValue = ref<'' | 'true' | 'false'>('')
const feedback = ref<SubmitResult | null>(null)

const items = computed(
  () => task.value?.items.filter((item) => item.item_type === type.value) ?? [],
)
const current = computed<TaskItem | null>(() => items.value[currentIndex.value] ?? null)
const optionEntries = computed(() =>
  Object.entries(current.value?.question?.options || {}).sort(([a], [b]) =>
    a.localeCompare(b),
  ),
)
const canSubmit = computed(() => {
  const questionType = current.value?.question?.question_type
  if (questionType === 'choice') return !!choice.value
  if (questionType === 'judge') return !!judgeValue.value
  return !!answerText.value.trim()
})
const isLast = computed(() => currentIndex.value >= items.value.length - 1)
const taskPercent = computed(() =>
  task.value ? percent(task.value.completed_count, task.value.total_count) : 0,
)
const petName = computed(() => task.value?.pet_name || '宠物')
const typeLabel = computed(() => TYPE_LABELS[type.value] || '练习')
const questionTypeLabel = computed(
  () => QUESTION_LABELS[current.value?.question?.question_type || ''] || '',
)
const answerPlaceholder = computed(() =>
  current.value?.question?.question_type === 'vertical'
    ? '只填最终结果，例如 35'
    : '输入你的答案',
)
const taskStatusText = computed(() => {
  if (task.value?.status === 'completed') return '已完成'
  if (task.value?.status === 'in_progress') return '进行中'
  return '未开始'
})
const resultTitle = computed(() =>
  task.value?.status === 'completed' ? '今天的任务完成啦' : '这一步完成啦',
)
const resultSub = computed(() =>
  task.value?.status === 'completed'
    ? `${petName.value}已经收到你的努力。`
    : '还有任务没完成，继续加油。',
)

function resetInputs() {
  answerText.value = ''
  choice.value = ''
  judgeValue.value = ''
  feedback.value = null
}

async function load() {
  loading.value = true
  try {
    await ensureSession()
    const child = currentChild()
    if (!child) {
      uni.switchTab({ url: '/pages/index/index' })
      return
    }

    let data: { task: TodayTask }
    try {
      data = await api.todayTask(child.id)
    } catch (error) {
      if (isApiCode(error, 'TASK_NOT_GENERATED')) {
        data = await api.openToday(child.id)
      } else {
        throw error
      }
    }
    task.value = data.task

    const pendingIndex = items.value.findIndex((item) => item.status === 'pending')
    if (!items.value.length || pendingIndex === -1) {
      currentIndex.value = 0
      finished.value = true
    } else {
      currentIndex.value = pendingIndex
      finished.value = false
    }
    resetInputs()
  } catch (error) {
    toastError(error)
  } finally {
    loading.value = false
  }
}

async function submit() {
  const item = current.value
  const child = currentChild()
  if (!item || !child || !item.question || submitting.value) return

  const questionType = item.question.question_type
  const text =
    questionType === 'choice'
      ? choice.value
      : questionType === 'judge'
        ? judgeValue.value
        : answerText.value.trim()
  if (!text) {
    toast('请先作答')
    return
  }

  submitting.value = true
  try {
    const result = await api.submitAnswer(
      child.id,
      item.id,
      text,
      newIdempotencyKey('answer'),
    )
    feedback.value = result
    item.status = 'completed'
    if (task.value) {
      task.value.completed_count = result.task.completed_count
      task.value.total_count = result.task.total_count
      task.value.status = result.task.status as TodayTask['status']
      task.value.base_reward_status =
        result.task.base_reward_status as TodayTask['base_reward_status']
      task.value.extra_reward_status =
        result.task.extra_reward_status as TodayTask['extra_reward_status']
    }
  } catch (error) {
    toastError(error)
  } finally {
    submitting.value = false
  }
}

function next() {
  if (isLast.value) {
    finished.value = true
    return
  }
  currentIndex.value += 1
  resetInputs()
}

function retryAll() {
  currentIndex.value = 0
  finished.value = false
  resetInputs()
}

function switchType() {
  const nextType = type.value === 'review' ? 'practice' : 'review'
  uni.redirectTo({ url: `/pages/practice/practice?type=${nextType}` })
}

function goHome() {
  uni.switchTab({ url: '/pages/index/index' })
}

function rewardText(status: string): string {
  if (status === 'claimed') return '已领取'
  if (status === 'claimable') return '领取'
  return '未达成'
}

async function claim(type: 'basic' | 'extra') {
  const child = currentChild()
  if (!child || !task.value) return
  try {
    const result = await api.claimReward(
      child.id,
      task.value.id,
      type,
      newIdempotencyKey('reward'),
    )
    task.value.base_reward_status =
      result.task.base_reward_status as TodayTask['base_reward_status']
    task.value.extra_reward_status =
      result.task.extra_reward_status as TodayTask['extra_reward_status']
    toast(`积分 +${result.points_granted}`, 'success')
  } catch (error) {
    toastError(error)
  }
}

onLoad((options) => {
  type.value = options?.type === 'review' ? 'review' : 'practice'
})

onShow(() => {
  load()
})
</script>

<style scoped>
.practice {
  padding-bottom: 40rpx;
}
.loading-card {
  display: flex;
  justify-content: center;
  padding: 60rpx 28rpx;
}

.empty-card {
  display: flex;
  flex-direction: column;
  gap: 14rpx;
}
.empty-sub {
  line-height: 1.6;
}
.empty-actions {
  display: flex;
  gap: 16rpx;
  margin-top: 18rpx;
}

.practice-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16rpx;
}
.index-text {
  margin-left: 14rpx;
}
.dots {
  display: flex;
  flex-wrap: wrap;
  gap: 10rpx;
  margin-bottom: 18rpx;
}
.dot {
  width: 22rpx;
  height: 12rpx;
  border-radius: 6rpx;
  background: #e6ddca;
}
.dot.done {
  background: var(--mint);
}
.dot.current {
  background: var(--red);
  width: 40rpx;
}

.qcard {
  padding: 34rpx 30rpx;
}
.pending-box {
  margin-bottom: 22rpx;
  padding: 18rpx 20rpx;
  border-radius: 18rpx;
  background: var(--sticky-soft);
  border: 2rpx dashed #e6c56a;
}
.pending-head {
  gap: 10rpx;
}
.pending-text {
  display: block;
  margin-top: 10rpx;
  font-size: 23rpx;
  line-height: 1.6;
  color: #8a6413;
}
.q-stem {
  display: block;
  font-size: 40rpx;
  line-height: 1.6;
  font-weight: 700;
  word-break: break-all;
}
.q-hint {
  display: block;
  margin-top: 12rpx;
}

.options {
  margin-top: 26rpx;
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}
.option {
  display: flex;
  align-items: center;
  gap: 18rpx;
  padding: 20rpx 22rpx;
  border-radius: 22rpx;
  border: 2rpx solid var(--line);
  background: var(--paper);
}
.option.selected {
  border-color: var(--red);
  background: var(--red-soft);
}
.opt-key {
  width: 52rpx;
  height: 52rpx;
  border-radius: 16rpx;
  background: var(--paper-2);
  border: 2rpx solid var(--line-strong);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 26rpx;
  flex: none;
}
.option.selected .opt-key {
  background: var(--red);
  border-color: var(--red);
  color: #fff;
}
.opt-text {
  font-size: 30rpx;
}

.judge-row {
  display: flex;
  gap: 20rpx;
  margin-top: 30rpx;
}
.judge-btn {
  flex: 1;
  height: 110rpx;
  border-radius: 26rpx;
  border: 2rpx solid var(--line);
  background: var(--paper);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 38rpx;
  font-weight: 800;
  color: var(--mint-deep);
}
.judge-btn.wrong {
  color: var(--red-deep);
}
.judge-btn.selected {
  background: var(--mint-soft);
  border-color: var(--mint);
}
.judge-btn.wrong.selected {
  background: var(--red-soft);
  border-color: var(--red);
}

.answer-area {
  margin-top: 28rpx;
}
.answer-input {
  height: 96rpx;
  padding: 0 26rpx;
  background: var(--paper);
  border: 2rpx solid var(--line-strong);
  border-radius: 22rpx;
  font-size: 36rpx;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.feedback {
  margin-top: 20rpx;
  border-left: 8rpx solid var(--mint);
}
.feedback.bad {
  border-left-color: var(--red);
}
.feedback-title {
  font-size: 32rpx;
  font-weight: 800;
}
.feedback.ok .feedback-title {
  color: var(--mint-deep);
}
.feedback.bad .feedback-title {
  color: var(--red-deep);
}
.feedback-line {
  display: block;
  margin-top: 16rpx;
  font-size: 27rpx;
  color: var(--ink-2);
}
.strong {
  font-weight: 800;
  color: var(--ink);
}
.feedback-expl {
  display: block;
  margin-top: 10rpx;
  font-size: 26rpx;
  line-height: 1.7;
  color: var(--ink-2);
}
.mint-text {
  display: block;
  margin-top: 10rpx;
  color: var(--mint-deep);
}
.red-text {
  display: block;
  margin-top: 10rpx;
  color: var(--red-deep);
}

.quiz-foot {
  margin-top: 26rpx;
}

.result-head {
  margin: 10rpx 4rpx 20rpx;
}
.result-sub {
  display: block;
  margin-top: 8rpx;
  font-size: 25rpx;
  color: var(--pencil);
}
.result-num {
  font-size: 64rpx;
  font-weight: 900;
  font-variant-numeric: tabular-nums;
}
.result-total {
  font-size: 28rpx;
  color: var(--pencil);
  font-weight: 500;
}
.result-label {
  margin-top: 4rpx;
}
.result-bar {
  margin-top: 18rpx;
}
.reward-box {
  margin-top: 24rpx;
  padding-top: 20rpx;
  border-top: 2rpx dashed var(--line);
}
.reward-row {
  display: flex;
  gap: 16rpx;
  margin: 16rpx 0 10rpx;
}
.reward-row .btn {
  flex: 1;
}
.not-complete {
  margin-top: 20rpx;
  padding: 18rpx 20rpx;
  background: var(--sticky-soft);
  border-radius: 16rpx;
  color: #8a6413;
}
.result-actions {
  display: flex;
  gap: 14rpx;
  margin-top: 24rpx;
}
.result-actions .btn {
  flex: 1;
  padding: 0 12rpx;
  font-size: 26rpx;
}
</style>

<template>
  <view class="page wrongbook">
    <view class="wrong-tabs">
      <view
        v-for="tabItem in tabs"
        :key="tabItem.key"
        class="wt"
        :class="{ active: tab === tabItem.key }"
        @tap="changeTab(tabItem.key)"
      >
        {{ tabItem.label }}
      </view>
    </view>

    <view v-if="loading" class="card loading-card">
      <text class="muted">正在翻错题本…</text>
    </view>

    <template v-else>
      <view v-if="!list.length" class="card empty-card">
        <text class="h2 kaiti">{{ emptyText }}</text>
        <text class="small muted empty-sub">
          {{
            tab === 'learning'
              ? '每次首答错误会自动收录到这里，答对一次就移出推荐。'
              : '继续练习，错题会在这里留下记录。'
          }}
        </text>
        <button class="btn btn-red empty-btn" @tap="goPractice">去做练习</button>
      </view>

      <view
        v-for="item in list"
        :key="item.id"
        class="card wrong-card"
        @tap="openDetail(item)"
      >
        <view class="spread">
          <view class="row">
            <text
              class="chip"
              :class="item.status === 'mastered' ? 'chip-mint' : 'chip-red'"
            >
              {{ item.status === 'mastered' ? '已掌握' : '未掌握' }}
            </text>
            <text class="small muted kp-name">{{ kpName(item.knowledge_point_id) }}</text>
          </view>
          <text class="small muted">{{ formatDateTime(item.first_wrong_at) }}</text>
        </view>

        <text class="wrong-stem">{{ item.question?.stem || '题目暂时不可用' }}</text>

        <view class="spread wrong-foot">
          <text class="small muted">已复习 {{ item.review_count }} 次</text>
          <text class="wrong-go">查看详情 ›</text>
        </view>
      </view>
    </template>

    <view v-if="detail" class="modal-mask" @tap="detail = null">
      <view class="modal-card" @tap.stop>
        <view class="spread">
          <text class="h3 kaiti">错题详情</text>
          <text class="modal-close" @tap="detail = null">关闭</text>
        </view>

        <scroll-view scroll-y class="modal-body detail-body">
          <text class="detail-stem">{{ detail.question.stem }}</text>

          <view class="detail-row">
            <text class="detail-k">我的答案</text>
            <text
              class="detail-v"
              :class="detail.first_answer?.is_correct ? 'ok' : 'bad'"
            >
              {{
                formatAnswer(
                  detail.first_answer?.answer_text || '',
                  detail.question.question_type,
                  detail.question.options,
                ) || '—'
              }}
            </text>
          </view>
          <view class="detail-row">
            <text class="detail-k">正确答案</text>
            <text class="detail-v strong">{{
              formatAnswer(
                detail.correct_answer,
                detail.question.question_type,
                detail.question.options,
              )
            }}</text>
          </view>

          <view class="detail-expl">
            <text class="detail-k">解析</text>
            <text class="detail-text">{{ detail.explanation }}</text>
          </view>

          <view class="row detail-status">
            <text
              class="chip"
              :class="detail.status === 'mastered' ? 'chip-mint' : 'chip-red'"
            >
              {{ detail.status === 'mastered' ? '已掌握' : '未掌握' }}
            </text>
            <text class="small muted">已复习 {{ detail.review_count }} 次</text>
          </view>
        </scroll-view>

        <button
          v-if="detail.status === 'learning'"
          class="btn btn-red btn-block detail-btn"
          @tap="goReview"
        >
          去复习这道题
        </button>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import {
  api,
  type KnowledgePoint,
  type WrongQuestionDetail,
  type WrongQuestionSummary,
} from '../../services/api'
import { currentChild, ensureSession } from '../../stores/session'
import { formatAnswer, formatDateTime, toastError } from '../../utils/format'

type TabKey = 'learning' | 'mastered' | 'all'

const tabs: Array<{ key: TabKey; label: string }> = [
  { key: 'learning', label: '未掌握' },
  { key: 'mastered', label: '已掌握' },
  { key: 'all', label: '全部' },
]

const tab = ref<TabKey>('learning')
const list = ref<WrongQuestionSummary[]>([])
const knowledgePoints = ref<KnowledgePoint[]>([])
const detail = ref<WrongQuestionDetail | null>(null)
const loading = ref(true)

const emptyText = ref('还没有错题')

function kpName(knowledgePointId: string): string {
  return (
    knowledgePoints.value.find((point) => point.id === knowledgePointId)?.name || '知识点'
  )
}

async function load() {
  loading.value = true
  try {
    await ensureSession()
    const child = currentChild()
    if (!child) {
      list.value = []
      return
    }
    const status = tab.value === 'all' ? undefined : tab.value
    const [data, kpData] = await Promise.all([
      api.wrongQuestions(child.id, status),
      knowledgePoints.value.length ? Promise.resolve(null) : api.knowledgePoints(),
    ])
    list.value = data.items
    if (kpData) {
      knowledgePoints.value = kpData.items
    }
    emptyText.value =
      tab.value === 'mastered'
        ? '还没有已掌握的错题'
        : tab.value === 'all'
          ? '错题本还是空的'
          : '还没有未掌握的错题'
  } catch (error) {
    toastError(error)
  } finally {
    loading.value = false
  }
}

function changeTab(key: TabKey) {
  if (tab.value === key) return
  tab.value = key
  load()
}

async function openDetail(item: WrongQuestionSummary) {
  const child = currentChild()
  if (!child) return
  try {
    detail.value = await api.wrongDetail(child.id, item.id)
  } catch (error) {
    toastError(error)
  }
}

function goPractice() {
  uni.navigateTo({ url: '/pages/practice/practice?type=practice' })
}

function goReview() {
  detail.value = null
  uni.navigateTo({ url: '/pages/practice/practice?type=review' })
}

onShow(() => {
  load()
})
</script>

<style scoped>
.wrong-tabs {
  display: flex;
  gap: 12rpx;
  padding: 8rpx;
  background: var(--paper-2);
  border: 2rpx solid var(--line);
  border-radius: 999rpx;
  margin-bottom: 20rpx;
}
.wt {
  flex: 1;
  text-align: center;
  padding: 14rpx 0;
  border-radius: 999rpx;
  font-size: 26rpx;
  color: var(--pencil);
}
.wt.active {
  background: var(--red);
  color: #fff;
  font-weight: 700;
}

.loading-card {
  display: flex;
  justify-content: center;
  padding: 60rpx 28rpx;
}

.empty-card {
  display: flex;
  flex-direction: column;
  gap: 12rpx;
  align-items: flex-start;
}
.empty-sub {
  line-height: 1.6;
}
.empty-btn {
  margin-top: 16rpx;
}

.wrong-card {
  padding: 24rpx 26rpx;
}
.kp-name {
  margin-left: 12rpx;
}
.wrong-stem {
  display: block;
  margin-top: 16rpx;
  font-size: 31rpx;
  font-weight: 700;
  line-height: 1.6;
}
.wrong-foot {
  margin-top: 16rpx;
  padding-top: 14rpx;
  border-top: 2rpx dashed var(--line);
}
.wrong-go {
  font-size: 24rpx;
  color: var(--red);
  font-weight: 700;
}

.detail-body {
  max-height: 54vh;
}
.detail-stem {
  display: block;
  font-size: 34rpx;
  font-weight: 700;
  line-height: 1.6;
}
.detail-row {
  display: flex;
  align-items: baseline;
  gap: 18rpx;
  margin-top: 18rpx;
}
.detail-k {
  font-size: 23rpx;
  color: var(--pencil);
  flex: none;
  min-width: 110rpx;
}
.detail-v {
  font-size: 30rpx;
  font-weight: 700;
}
.detail-v.ok {
  color: var(--mint-deep);
}
.detail-v.bad {
  color: var(--red-deep);
}
.strong {
  font-weight: 800;
}
.detail-expl {
  margin-top: 20rpx;
  padding: 18rpx 20rpx;
  background: var(--paper);
  border-radius: 18rpx;
  border: 2rpx solid var(--line);
}
.detail-text {
  display: block;
  margin-top: 8rpx;
  font-size: 26rpx;
  line-height: 1.7;
  color: var(--ink-2);
}
.detail-status {
  gap: 14rpx;
  margin-top: 20rpx;
}
.detail-btn {
  margin-top: 22rpx;
}
</style>

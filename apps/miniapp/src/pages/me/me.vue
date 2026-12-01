<template>
  <view class="page me-page">
    <view class="card me-card">
      <view class="avatar">
        <text class="avatar-text">{{ avatarText }}</text>
      </view>
      <view class="grow">
        <text class="me-name">{{ child?.nickname || '同学' }}</text>
        <view class="row me-chips">
          <text class="chip">{{ child?.grade || '二年级' }}</text>
          <text class="chip">{{ child?.subject || '数学' }}</text>
        </view>
      </view>
      <text class="chip chip-sticky">今日加油</text>
    </view>

    <view class="me-stats">
      <view class="me-stat">
        <text class="k">积分余额</text>
        <text class="v">{{ progress?.points_balance ?? 0 }}</text>
      </view>
      <view class="me-stat">
        <text class="k">今日完成</text>
        <text class="v">
          {{ progress?.today.completed ?? 0 }}<text class="v-sub">/{{ progress?.today.total ?? 0 }}</text>
        </text>
      </view>
      <view class="me-stat">
        <text class="k">徽章</text>
        <text class="v">
          {{ progress?.badges.claimed ?? 0 }}<text class="v-sub">/{{ progress?.badges.total ?? 0 }}</text>
        </text>
      </view>
    </view>

    <view class="section-head">
      <text class="h2 kaiti">积分小账本</text>
      <text class="small muted">最近记录</text>
    </view>

    <view class="card ledger-card">
      <view v-if="loading" class="ledger-empty">
        <text class="small muted">正在翻账本…</text>
      </view>
      <view v-else-if="!ledger.length" class="ledger-empty">
        <text class="small muted">还没有积分记录，完成任务就能攒积分。</text>
      </view>
      <view v-for="entry in ledger" :key="entry.id" class="ledger-row">
        <view class="grow">
          <text class="ledger-source">{{ sourceLabel(entry.source_type) }}</text>
          <text class="small muted ledger-note">{{ entry.note }}</text>
          <text class="small muted ledger-time">{{ formatDateTime(entry.created_at) }}</text>
        </view>
        <text class="ledger-amount" :class="entry.change_amount >= 0 ? 'plus' : 'minus'">
          {{ entry.change_amount >= 0 ? '+' : '' }}{{ entry.change_amount }}
        </text>
      </view>
    </view>

    <view class="menu-list">
      <view class="menu-item" @tap="openParent">
        <text class="mi-title">家长中心</text>
        <text class="mi-sub">PIN 进入 · 查看学习情况</text>
        <text class="chev">›</text>
      </view>
      <view class="menu-item" @tap="privacyOpen = true">
        <text class="mi-title">隐私说明</text>
        <text class="mi-sub">题目图片与语音</text>
        <text class="chev">›</text>
      </view>
      <view class="menu-item" @tap="aboutOpen = true">
        <text class="mi-title">关于乐学萌宠</text>
        <text class="mi-sub">v0.1 演示</text>
        <text class="chev">›</text>
      </view>
    </view>

    <text class="foot-note">学生端只展示进步与积分，首答正确率在家长端查看。</text>

    <view v-if="privacyOpen" class="modal-mask" @tap="privacyOpen = false">
      <view class="modal-card" @tap.stop>
        <view class="spread">
          <text class="h3 kaiti">隐私说明</text>
          <text class="modal-close" @tap="privacyOpen = false">关闭</text>
        </view>
        <scroll-view scroll-y class="modal-body">
          <text class="doc-text">
本产品用于小学二年级数学学习演示，包含题目识别、语音提问与宠物养成功能。

我们收集：学生昵称、年级、题目图片、作答内容、语音提问与辅导记录，只收集与学习演示有关的信息。

我们如何使用：题目图片与语音用于识别、辅导与错题复习；记录保存在演示环境中，演示结束后可以统一删除。

我们不会做什么：不会把孩子的图片与语音用于广告；不宣称使用本产品能提高考试成绩；AI 只提供辅导，不参与判分与奖励。
          </text>
        </scroll-view>
      </view>
    </view>

    <view v-if="aboutOpen" class="modal-mask" @tap="aboutOpen = false">
      <view class="modal-card" @tap.stop>
        <view class="spread">
          <text class="h3 kaiti">关于乐学萌宠</text>
          <text class="modal-close" @tap="aboutOpen = false">关闭</text>
        </view>
        <view class="modal-body">
          <text class="doc-text">
乐学萌宠 v0.1 · 演示版

二年级数学 · 每日任务 · 拍照/语音辅导 · 错题复习 · 宠物养成。

判分、积分与宠物成长由确定性规则控制；AI 只提供辅导，不参与判定。
          </text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, type LedgerEntry, type Progress } from '../../services/api'
import { currentChild, ensureSession } from '../../stores/session'
import {
  SOURCE_LABELS,
  formatDateTime,
  toastError,
} from '../../utils/format'

const progress = ref<Progress | null>(null)
const ledger = ref<LedgerEntry[]>([])
const loading = ref(true)
const privacyOpen = ref(false)
const aboutOpen = ref(false)

const child = computed(() => currentChild())
const avatarText = computed(() => (child.value?.nickname || '乐').slice(0, 1))

function sourceLabel(sourceType: string): string {
  return SOURCE_LABELS[sourceType] || sourceType
}

async function load() {
  loading.value = true
  try {
    await ensureSession()
    const current = currentChild()
    if (!current) {
      progress.value = null
      ledger.value = []
      return
    }
    const [progressData, ledgerData] = await Promise.all([
      api.progress(current.id),
      api.ledger(current.id),
    ])
    progress.value = progressData
    ledger.value = ledgerData.items
  } catch (error) {
    toastError(error)
  } finally {
    loading.value = false
  }
}

function openParent() {
  uni.navigateTo({ url: '/pages/parent/pin' })
}

onShow(() => {
  load()
})
</script>

<style scoped>
.me-card {
  display: flex;
  align-items: center;
  gap: 20rpx;
}
.avatar {
  width: 96rpx;
  height: 96rpx;
  border-radius: 30rpx;
  background: var(--blue-soft);
  display: flex;
  align-items: center;
  justify-content: center;
  border: 2rpx solid #cfdde9;
}
.avatar-text {
  font-family: "KaiTi", "STKaiti", serif;
  font-size: 46rpx;
  font-weight: 800;
  color: #3c5d7a;
}
.me-name {
  display: block;
  font-size: 36rpx;
  font-weight: 800;
}
.me-chips {
  gap: 10rpx;
  margin-top: 8rpx;
}

.me-stats {
  display: flex;
  gap: 14rpx;
  margin-top: 18rpx;
}
.me-stat {
  flex: 1;
  background: var(--paper-2);
  border: 2rpx solid var(--line);
  border-radius: 22rpx;
  padding: 18rpx;
}
.me-stat .k {
  display: block;
  font-size: 22rpx;
  color: var(--pencil);
}
.me-stat .v {
  display: block;
  margin-top: 6rpx;
  font-size: 38rpx;
  font-weight: 900;
}
.v-sub {
  font-size: 22rpx;
  color: var(--pencil);
  font-weight: 500;
}

.ledger-card {
  padding: 8rpx 24rpx;
}
.ledger-empty {
  padding: 30rpx 0;
  text-align: center;
}
.ledger-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 18rpx 0;
  border-bottom: 2rpx dashed var(--line);
}
.ledger-row:last-child {
  border-bottom: none;
}
.ledger-source {
  display: block;
  font-size: 27rpx;
  font-weight: 700;
}
.ledger-note {
  display: block;
  margin-top: 2rpx;
}
.ledger-time {
  display: block;
  margin-top: 2rpx;
  font-size: 21rpx;
}
.ledger-amount {
  font-size: 34rpx;
  font-weight: 900;
  font-variant-numeric: tabular-nums;
}
.ledger-amount.plus {
  color: var(--mint-deep);
}
.ledger-amount.minus {
  color: var(--red-deep);
}

.menu-list {
  margin-top: 24rpx;
  background: var(--paper-2);
  border: 2rpx solid var(--line);
  border-radius: 28rpx;
  overflow: hidden;
}
.menu-item {
  display: flex;
  align-items: center;
  gap: 12rpx;
  padding: 26rpx 24rpx;
  border-bottom: 2rpx dashed var(--line);
}
.menu-item:last-child {
  border-bottom: none;
}
.mi-title {
  font-size: 28rpx;
  font-weight: 700;
}
.mi-sub {
  margin-left: auto;
  font-size: 22rpx;
  color: var(--pencil);
}
.chev {
  font-size: 34rpx;
  color: var(--line-strong);
}

.doc-text {
  display: block;
  white-space: pre-wrap;
  font-size: 26rpx;
  line-height: 1.8;
  color: var(--ink-2);
}
</style>

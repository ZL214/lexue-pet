<template>
  <view class="page parent-pin-page">
    <view v-if="loading" class="card loading-card">
      <text class="muted">正在准备家长中心…</text>
    </view>

    <template v-else-if="!child">
      <view class="card">
        <text class="h2 kaiti">还没有孩子档案</text>
        <text class="small muted block-sub">先回学生端完成首次设置，再进入家长中心。</text>
        <button class="btn btn-red btn-block" @tap="backStudent">回学生端</button>
      </view>
    </template>

    <template v-else-if="!session.consent?.agreed">
      <view class="card">
        <view class="kicker">家长首次进入</view>
        <text class="h1 kaiti consent-title">监护人同意与隐私说明</text>
        <scroll-view scroll-y class="consent-doc">
          <text class="doc-text">
本产品用于小学二年级数学学习演示，包含题目识别、语音提问与宠物养成功能。

我们收集：学生昵称、年级、题目图片、作答内容、语音提问与辅导记录，只收集与学习演示有关的信息。

我们如何使用：题目图片与语音用于识别、辅导与错题复习；记录保存在演示环境中，演示结束后可以统一删除。

我们不会做什么：不会把孩子的图片与语音用于广告；不宣称使用本产品能提高考试成绩；AI 只提供辅导，不参与判分与奖励。
          </text>
        </scroll-view>
        <view class="consent-row" @tap="agreed = !agreed">
          <view class="checkbox" :class="{ on: agreed }">
            <text v-if="agreed" class="check-mark">✓</text>
          </view>
          <text class="small consent-text">我是孩子的监护人，已阅读并同意上述说明。</text>
        </view>
        <button class="btn btn-red btn-block" :disabled="!agreed || agreeing" :loading="agreeing" @tap="agree">
          同意并继续
        </button>
        <text class="foot-note">同意记录会保存版本与时间。</text>
      </view>
    </template>

    <template v-else-if="mode === 'set'">
      <view class="card pin-card">
        <view class="lock-badge">🔒</view>
        <text class="h1 kaiti center">设置家长 PIN</text>
        <text class="small muted center pin-sub">设置 4 位数字，之后进入家长中心需要验证。</text>

        <view class="field">
          <text class="field-label">新 PIN</text>
          <input v-model="newPin" class="input pin-input" type="number" password maxlength="4" placeholder="4 位数字" />
        </view>
        <view class="field">
          <text class="field-label">确认 PIN</text>
          <input v-model="confirmPin" class="input pin-input" type="number" password maxlength="4" placeholder="再输入一次" />
        </view>

        <button class="btn btn-red btn-block" :loading="saving" :disabled="saving" @tap="setPin">
          保存并进入
        </button>
        <button class="btn btn-ghost btn-block back-btn" @tap="backStudent">先回学生端</button>
      </view>
    </template>

    <template v-else>
      <view class="card pin-card">
        <view class="lock-badge">🔒</view>
        <text class="h1 kaiti center">家长模式</text>
        <text class="small muted center pin-sub">输入 4 位 PIN，查看孩子的学习情况。</text>

        <view class="pin-dots">
          <view v-for="index in 4" :key="index" class="pin-dot" :class="{ filled: pin.length >= index }" />
        </view>
        <input
          v-model="pin"
          class="input pin-input"
          type="number"
          password
          maxlength="4"
          placeholder="输入 4 位 PIN"
          @confirm="enter"
        />

        <button class="btn btn-red btn-block" :loading="saving" :disabled="saving || pin.length !== 4" @tap="enter">
          进入家长中心
        </button>
        <text v-if="session.account?.pin_set" class="small muted center pin-hint">
          演示账号默认 PIN：1234，可在家长中心修改。
        </text>
        <button class="btn btn-ghost btn-block back-btn" @tap="backStudent">先回学生端</button>
      </view>
    </template>
  </view>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api } from '../../services/api'
import { isApiCode } from '../../services/request'
import { agreeConsent, currentChild, ensureSession, session } from '../../stores/session'
import { toast, toastError } from '../../utils/format'

const loading = ref(true)
const saving = ref(false)
const agreeing = ref(false)
const agreed = ref(false)
const mode = ref<'enter' | 'set'>('enter')
const pin = ref('')
const newPin = ref('')
const confirmPin = ref('')

const child = computed(() => currentChild())

async function load() {
  loading.value = true
  try {
    await ensureSession()
    mode.value = session.account?.pin_set ? 'enter' : 'set'
  } catch (error) {
    toastError(error)
  } finally {
    loading.value = false
  }
}

async function agree() {
  if (!agreed.value || agreeing.value) return
  agreeing.value = true
  try {
    await agreeConsent()
    agreed.value = false
    mode.value = session.account?.pin_set ? 'enter' : 'set'
    toast('已记录监护人同意', 'success')
  } catch (error) {
    toastError(error)
  } finally {
    agreeing.value = false
  }
}

async function enter() {
  if (pin.value.length !== 4 || saving.value) return
  saving.value = true
  try {
    const result = await api.enterParentMode(pin.value)
    uni.setStorageSync('lexue_parent_token', result.parent_mode_token)
    uni.redirectTo({ url: '/pages/parent/center' })
  } catch (error) {
    if (isApiCode(error, 'PIN_NOT_SET')) {
      mode.value = 'set'
      toast('请先设置家长 PIN')
    } else {
      toastError(error)
    }
  } finally {
    saving.value = false
  }
}

async function setPin() {
  if (saving.value) return
  if (newPin.value.length !== 4) {
    toast('请输入 4 位新 PIN')
    return
  }
  if (newPin.value !== confirmPin.value) {
    toast('两次输入的 PIN 不一致')
    return
  }
  saving.value = true
  try {
    await api.setParentPin(newPin.value)
    if (session.account) {
      session.account.pin_set = true
    }
    const result = await api.enterParentMode(newPin.value)
    uni.setStorageSync('lexue_parent_token', result.parent_mode_token)
    uni.redirectTo({ url: '/pages/parent/center' })
  } catch (error) {
    toastError(error)
  } finally {
    saving.value = false
  }
}

function backStudent() {
  uni.switchTab({ url: '/pages/me/me' })
}

onShow(() => {
  load()
})
</script>

<style scoped>
.loading-card {
  display: flex;
  justify-content: center;
  padding: 60rpx 28rpx;
}
.block-sub {
  display: block;
  margin: 12rpx 0 24rpx;
  line-height: 1.6;
}
.kicker {
  font-size: 22rpx;
  color: var(--pencil);
  letter-spacing: 0.08em;
}
.consent-title {
  display: block;
  margin-top: 8rpx;
}
.consent-doc {
  max-height: 40vh;
  margin-top: 18rpx;
  padding: 20rpx;
  background: var(--paper);
  border-radius: 20rpx;
}
.doc-text {
  font-size: 25rpx;
  line-height: 1.8;
  color: var(--ink-2);
  white-space: pre-wrap;
}
.consent-row {
  display: flex;
  align-items: flex-start;
  gap: 14rpx;
  margin: 24rpx 0;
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
.pin-card {
  margin-top: 60rpx;
  padding: 44rpx 32rpx;
}
.lock-badge {
  width: 100rpx;
  height: 100rpx;
  margin: 0 auto 18rpx;
  border-radius: 30rpx;
  background: var(--sticky-soft);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 46rpx;
}
.pin-sub {
  display: block;
  margin: 12rpx 0 28rpx;
  line-height: 1.6;
}
.pin-dots {
  display: flex;
  justify-content: center;
  gap: 24rpx;
  margin: 10rpx 0 32rpx;
}
.pin-dot {
  width: 28rpx;
  height: 28rpx;
  border-radius: 50%;
  border: 2rpx solid var(--line-strong);
  background: var(--paper);
}
.pin-dot.filled {
  background: var(--red);
  border-color: var(--red);
}
.pin-input {
  letter-spacing: 0.4em;
  text-align: center;
  margin-bottom: 22rpx;
}
.pin-hint {
  display: block;
  margin-top: 18rpx;
}
.back-btn {
  margin-top: 16rpx;
}
</style>

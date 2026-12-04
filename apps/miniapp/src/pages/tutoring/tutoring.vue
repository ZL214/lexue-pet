<template>
  <view class="page tutoring-page">
    <view class="tutor-head">
      <view>
        <text class="h1 kaiti">拍照问{{ petName }}</text>
        <text class="small muted head-sub">先确认题目，再一步步讲；不直接给答案。</text>
      </view>
      <text v-if="session" class="chip chip-sticky">{{ session.status === 'ended' ? '已结束' : '辅导中' }}</text>
    </view>

    <view v-if="!session" class="card start-card">
      <view class="camera-icon">◉</view>
      <text class="h2 kaiti">拍一道题</text>
      <text class="small muted start-sub">只拍一道题；多题会提示重拍。确认识别文本后开始辅导。</text>
      <!-- #ifdef MP-WEIXIN -->
      <view class="row camera-entry">
        <button class="btn btn-red camera-entry-btn" :loading="uploading" :disabled="uploading" @tap="openCamera">
          拍照
        </button>
        <button class="btn btn-ghost camera-entry-btn" :disabled="uploading" @tap="chooseFromAlbum">
          从相册选择
        </button>
      </view>
      <!-- #endif -->
      <!-- #ifndef MP-WEIXIN -->
      <button class="btn btn-red btn-block" :loading="uploading" :disabled="uploading" @tap="chooseImage">
        拍照 / 从相册选择
      </button>
      <!-- #endif -->
      <text class="foot-note">拍照/选图后可在微信中裁剪；图片只用于本次辅导演示。</text>
    </view>

    <template v-else>
      <view class="card recognize-card">
        <view class="spread">
          <text class="h3 kaiti">识别确认</text>
          <view class="row">
            <text v-if="session.match_type === 'question'" class="chip chip-mint">已匹配题库</text>
            <text v-else-if="session.match_type === 'knowledge_point'" class="chip chip-sticky">按知识点辅导</text>
            <text v-else class="chip">未匹配题库</text>
          </view>
        </view>
        <text class="recognized-stem">{{ confirmedText || '正在识别…' }}</text>
        <view v-if="recognitionMeta" class="meta-line">
          <text class="small muted">{{ recognitionMeta }}</text>
        </view>
        <textarea
          v-model="confirmedText"
          class="textarea confirm-input"
          maxlength="2000"
          :disabled="!!session.confirmed_text"
          placeholder="识别不准确时，请家长或学生手动修正"
        />
        <view class="row recognize-actions">
          <button v-if="!session.confirmed_text" class="btn btn-red" :loading="confirming" @tap="confirmQuestion">
            确认题目，开始辅导
          </button>
          <button v-else class="btn btn-ghost" @tap="previewImage">查看原图</button>
          <button v-if="!session.confirmed_text" class="btn btn-ghost" @tap="resetSession">重新拍</button>
          <button v-else class="btn btn-ghost" @tap="resetSession">重新拍一题</button>
        </view>
      </view>

      <view v-if="session.confirmed_text" class="card chat-card">
        <view class="spread chat-head">
          <text class="h3 kaiti">和{{ petName }}聊聊</text>
          <text class="small muted">本会话可追问 {{ followUpRemaining }} 次 · 今日辅导 {{ quota.used }}/{{ quota.limit }} 次</text>
        </view>
        <text class="small muted chat-hint">一次提问会生成 1–3 条分步提示，不按提示条数计次。</text>

        <view v-if="!turns.length" class="empty-line">把不懂的地方告诉{{ petName }}，它会一步步提示你。</view>
        <view v-for="turn in turns" :key="turn.id" class="turn-item" :class="turn.speaker">
          <view class="turn-bubble">
            <text class="turn-who">{{ turn.speaker === 'student' ? '我' : petName }}</text>
            <text class="turn-content">{{ turn.content_text || turn.transcript_text }}</text>
            <view class="turn-foot">
              <text v-if="turn.is_degraded" class="small muted">基础解析</text>
              <button
                v-if="turn.reply_audio_url"
                class="audio-btn"
                @tap="playAudio(turn.reply_audio_url, turn.id)"
              >
                {{ playingTurnId === turn.id ? (audioPaused ? '▶ 继续' : '⏸ 暂停') : '▶ 听语音' }}
              </button>
            </view>
          </view>
        </view>

        <view v-if="pendingVoiceTurn" class="voice-confirm">
          <text class="small">语音转写确认：</text>
          <input v-model="pendingTranscript" class="input" maxlength="1000" />
          <view class="row">
            <button class="btn btn-sm btn-red" :loading="sending" @tap="confirmVoiceTranscript">对，继续</button>
            <button class="btn btn-sm btn-ghost" @tap="cancelVoiceTurn">不对，重录</button>
          </view>
        </view>

        <view v-if="session.status === 'active'" class="chat-input">
          <input
            v-model="questionText"
            class="input"
            placeholder="说说你卡在哪一步…"
            :disabled="sending"
            @confirm="sendText"
          />
          <button class="btn btn-red btn-sm" :loading="sending" :disabled="sending" @tap="sendText">
            发送
          </button>
          <button class="voice-btn" :class="{ recording }" :disabled="sending" @tap="toggleRecord">
            {{ recording ? '停止' : '🎤' }}
          </button>
        </view>
        <view v-else class="ended-note">
          <text class="small muted">本次辅导已结束。</text>
          <button class="btn btn-ghost btn-sm" @tap="resetSession">重新拍一题</button>
        </view>

        <button class="btn btn-ghost btn-block end-btn" @tap="endSession">结束本次辅导</button>
      </view>
    </template>

    <!-- #ifdef MP-WEIXIN -->
    <view v-if="cameraOpen" class="camera-overlay">
      <camera class="camera-view" device-position="back" flash="off" @error="onCameraError"></camera>
      <view class="camera-toolbar">
        <button class="camera-cancel" @tap="closeCamera">取消</button>
        <button class="camera-shutter" :loading="uploading" @tap="capturePhoto">拍摄</button>
      </view>
    </view>
    <!-- #endif -->
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import {
  api,
  type TutoringSessionData,
  type TutoringTurn,
  type TutoringTurnResult,
} from '../../services/api'
import {
  downloadMedia,
  isApiCode,
} from '../../services/request'
import { currentChild, ensureSession, session as appSession } from '../../stores/session'
import { toast, toastError } from '../../utils/format'

const uploading = ref(false)
const cameraOpen = ref(false)
const confirming = ref(false)
const sending = ref(false)
const recording = ref(false)
// 语音讲解播放状态：同一条提示再次点击切换暂停/继续，实现「支持暂停播放」
const playingTurnId = ref<string | null>(null)
const audioPaused = ref(false)
const session = ref<TutoringSessionData | null>(null)
const turns = ref<TutoringTurn[]>([])
const confirmedText = ref('')
const questionText = ref('')
const followUpRemaining = ref(3)
const quota = ref({ limit: 5, used: 0, remaining: 5 })
const pendingVoiceTurn = ref<TutoringTurnResult | null>(null)
const pendingTranscript = ref('')
const petName = ref('宠物')
let recorder: UniApp.RecorderManager | null = null
let audioContext: UniApp.InnerAudioContext | null = null

const recognitionMeta = computed(() => {
  const data = session.value?.recognition
  if (!data) return ''
  const bits: string[] = []
  if (data.numbers?.length) bits.push(`数字：${data.numbers.join('、')}`)
  if (data.symbols?.length) bits.push(`符号：${data.symbols.join(' ')}`)
  if (data.handwriting_answer) bits.push(`手写答案：${data.handwriting_answer}`)
  if (data.uncertain_fields?.length) bits.push(`请检查：${data.uncertain_fields.join('、')}`)
  return bits.join(' · ')
})

const child = computed(() => currentChild())

async function loadPetName() {
  const current = child.value
  if (!current) return
  try {
    const progress = await api.progress(current.id)
    petName.value = progress.pet_name || '宠物'
  } catch {
    // 名称只影响文案
  }
}

async function maybeEditImage(path: string): Promise<string> {
  const wxApi = typeof wx !== 'undefined' ? wx : undefined
  if (!wxApi || typeof wxApi.editImage !== 'function') return path
  return new Promise((resolve) => {
    wxApi.editImage({
      src: path,
      success: (result: { tempFilePath?: string }) =>
        resolve(result.tempFilePath || path),
      fail: () => resolve(path),
    })
  })
}

async function handleCapturedImage(path: string) {
  const current = child.value
  if (!current || uploading.value) return
  uploading.value = true
  try {
    const editedPath = await maybeEditImage(path)
    const data = await api.createTutoringSession(current.id, editedPath)
    session.value = data
    confirmedText.value = data.recognition?.stem || data.recognized_text || ''
    turns.value = []
    await loadPetName()
  } catch (error) {
    if (isApiCode(error, 'AI_UNAVAILABLE')) {
      toast('题目识别服务暂不可用，请稍后再试')
    } else {
      toastError(error)
    }
  } finally {
    uploading.value = false
  }
}

function pickImage(sourceTypes: Array<'camera' | 'album'>) {
  const current = child.value
  if (!current || uploading.value) return
  uni.chooseImage({
    count: 1,
    sizeType: ['compressed'],
    sourceType: sourceTypes,
    success: (result) => {
      const path = result.tempFilePaths?.[0]
      if (path) void handleCapturedImage(path)
    },
  })
}

function chooseImage() {
  pickImage(['camera', 'album'])
}

function chooseFromAlbum() {
  pickImage(['album'])
}

function openCamera() {
  cameraOpen.value = true
}

function closeCamera() {
  cameraOpen.value = false
}

function onCameraError() {
  closeCamera()
  toast('无法打开相机，请检查相机权限')
}

function capturePhoto() {
  const context = (uni as any).createCameraContext()
  if (!context) {
    toast('当前环境不支持相机')
    return
  }
  context.takePhoto({
    quality: 'high',
    success: (result: { tempImagePath?: string }) => {
      cameraOpen.value = false
      if (result.tempImagePath) void handleCapturedImage(result.tempImagePath)
    },
    fail: () => toast('拍照失败，请检查相机权限'),
  })
}

async function confirmQuestion() {
  const current = child.value
  if (!current || !session.value || confirming.value) return
  const text = confirmedText.value.trim()
  if (!text) {
    toast('请先确认题目文本')
    return
  }
  confirming.value = true
  try {
    const result = await api.confirmTutoringSession(current.id, session.value.session_id, text)
    session.value.confirmed_text = result.confirmed_text
    session.value.match_type = result.match_type
    session.value.question_id = result.question_id
    session.value.knowledge_point_id = result.knowledge_point_id
    toast('题目已确认', 'success')
  } catch (error) {
    toastError(error)
  } finally {
    confirming.value = false
  }
}

async function refreshSession() {
  const current = child.value
  if (!current || !session.value) return
  try {
    const detail = await api.tutoringSession(current.id, session.value.session_id)
    session.value = detail.session
    turns.value = detail.turns
    followUpRemaining.value = Math.max(0, 3 - Math.max(0, detail.turns.filter((t) => t.speaker === 'student').length - 1))
    if (detail.session.status === 'ended') {
      quota.value = { ...quota.value }
    }
  } catch (error) {
    toastError(error)
  }
}

async function sendTurn(turn: TutoringTurnResult) {
  const current = child.value
  if (!current || !session.value) return
  followUpRemaining.value = turn.follow_up_remaining
  quota.value = turn.daily_quota
  if (turn.requires_confirmation) {
    pendingVoiceTurn.value = turn
    pendingTranscript.value = turn.transcript_text || ''
    return
  }
  await requestTutorReply(turn.turn_id)
}

async function requestTutorReply(turnId: string) {
  const current = child.value
  if (!current || !session.value) return
  sending.value = true
  try {
    const reply = await api.tutorReplies(current.id, session.value.session_id, turnId)
    followUpRemaining.value = reply.follow_up_remaining
    quota.value = reply.daily_quota
    if (reply.degraded) toast('模型暂不可用，先展示题库解析')
    await refreshSession()
  } catch (error) {
    if (isApiCode(error, 'AI_UNAVAILABLE')) {
      toast('辅导服务暂不可用，请稍后再试')
    } else {
      toastError(error)
    }
    await refreshSession()
  } finally {
    sending.value = false
  }
}

async function sendText() {
  const current = child.value
  if (!current || !session.value || sending.value) return
  const text = questionText.value.trim()
  if (!text) {
    toast('先说说你卡在哪里')
    return
  }
  sending.value = true
  try {
    const turn = await api.createTextTutoringTurn(current.id, session.value.session_id, text)
    questionText.value = ''
    await sendTurn(turn)
  } catch (error) {
    toastError(error)
  } finally {
    sending.value = false
  }
}

async function confirmVoiceTranscript() {
  const current = child.value
  if (!current || !pendingVoiceTurn.value || sending.value) return
  const text = pendingTranscript.value.trim()
  if (!text) {
    toast('请确认转写内容')
    return
  }
  sending.value = true
  try {
    await api.confirmTutoringTranscript(current.id, pendingVoiceTurn.value.turn_id, text)
    const turnId = pendingVoiceTurn.value.turn_id
    pendingVoiceTurn.value = null
    pendingTranscript.value = ''
    await requestTutorReply(turnId)
  } catch (error) {
    toastError(error)
  } finally {
    sending.value = false
  }
}

function cancelVoiceTurn() {
  pendingVoiceTurn.value = null
  pendingTranscript.value = ''
}

function setupRecorder() {
  try {
    recorder = uni.getRecorderManager()
    recorder.onStop(async (result) => {
      recording.value = false
      const current = child.value
      if (!current || !session.value || !result.tempFilePath) return
      sending.value = true
      try {
        const turn = await api.createVoiceTutoringTurn(current.id, session.value.session_id, result.tempFilePath)
        await sendTurn(turn)
      } catch (error) {
        if (isApiCode(error, 'AI_UNAVAILABLE')) {
          toast('语音识别暂不可用，可以先用文字提问')
        } else {
          toastError(error)
        }
      } finally {
        sending.value = false
      }
    })
    recorder.onError(() => {
      recording.value = false
      toast('录音失败，请检查麦克风权限')
    })
  } catch {
    recorder = null
  }
}

function toggleRecord() {
  if (!recorder) {
    toast('当前设备不支持录音，可以先用文字提问')
    return
  }
  if (recording.value) {
    recorder.stop()
    return
  }
  try {
    recorder.start({
      duration: 30000,
      format: 'mp3',
      sampleRate: 16000,
      numberOfChannels: 1,
      encodeBitRate: 64000,
    })
    recording.value = true
  } catch {
    toast('无法开始录音')
  }
}

async function playAudio(path: string, turnId?: string) {
  // 同一条提示：已暂停则继续，正在播则暂停
  if (turnId && playingTurnId.value === turnId && audioContext) {
    if (audioPaused.value) {
      audioContext.play()
      audioPaused.value = false
    } else {
      audioContext.pause()
      audioPaused.value = true
    }
    return
  }
  try {
    const local = await downloadMedia(path)
    audioContext?.destroy()
    audioContext = uni.createInnerAudioContext()
    audioContext.src = local
    playingTurnId.value = turnId ?? null
    audioPaused.value = false
    audioContext.onEnded(() => {
      playingTurnId.value = null
      audioPaused.value = false
      audioContext?.destroy()
    })
    audioContext.onError(() => {
      playingTurnId.value = null
      audioPaused.value = false
    })
    audioContext.play()
  } catch (error) {
    toastError(error)
  }
}

async function previewImage() {
  if (!session.value?.image_url) return
  try {
    const local = await downloadMedia(session.value.image_url)
    uni.previewImage({ urls: [local] })
  } catch (error) {
    toastError(error)
  }
}

async function endSession() {
  const current = child.value
  if (!current || !session.value) return
  try {
    await api.endTutoringSession(current.id, session.value.session_id)
    await refreshSession()
    toast('辅导已结束', 'success')
  } catch (error) {
    toastError(error)
  }
}

function resetSession() {
  audioContext?.destroy()
  audioContext = null
  playingTurnId.value = null
  audioPaused.value = false
  session.value = null
  turns.value = []
  confirmedText.value = ''
  questionText.value = ''
  pendingVoiceTurn.value = null
  pendingTranscript.value = ''
}

async function load() {
  await ensureSession()
  await loadPetName()
  if (appSession.children.length === 0) {
    uni.switchTab({ url: '/pages/index/index' })
  }
}

onMounted(() => {
  setupRecorder()
})

onShow(() => {
  load()
})
</script>

<style scoped>
.tutoring-page {
  padding-bottom: 50rpx;
}
.tutor-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin: 4rpx 4rpx 20rpx;
}
.head-sub {
  display: block;
  margin-top: 8rpx;
}
.start-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 50rpx 32rpx;
  text-align: center;
}
.camera-icon {
  width: 110rpx;
  height: 110rpx;
  border-radius: 34rpx;
  background: var(--red-soft);
  color: var(--red);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 54rpx;
  margin-bottom: 18rpx;
}
.start-sub {
  display: block;
  margin: 12rpx 0 28rpx;
  line-height: 1.7;
}
.camera-entry {
  width: 100%;
  gap: 12rpx;
  margin-bottom: 20rpx;
}
.camera-entry-btn {
  flex: 1;
}
.camera-overlay {
  position: fixed;
  inset: 0;
  z-index: 9999;
  background: #000;
}
.camera-view {
  width: 100%;
  height: 100%;
}
.camera-toolbar {
  position: absolute;
  left: 0;
  right: 0;
  bottom: calc(60rpx + env(safe-area-inset-bottom));
  display: flex;
  align-items: center;
  justify-content: space-around;
  padding: 0 60rpx;
}
.camera-cancel,
.camera-shutter {
  border: none;
  border-radius: 50%;
  width: 120rpx;
  height: 120rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28rpx;
}
.camera-cancel {
  background: rgba(255, 255, 255, 0.2);
  color: #fff;
}
.camera-shutter {
  background: #fff;
  color: #000;
  border: 8rpx solid rgba(255, 255, 255, 0.45);
}
.recognized-stem {
  display: block;
  margin-top: 18rpx;
  padding: 20rpx;
  background: var(--paper);
  border-radius: 18rpx;
  font-size: 30rpx;
  font-weight: 700;
  line-height: 1.6;
}
.meta-line {
  margin-top: 12rpx;
}
.confirm-input {
  margin-top: 16rpx;
  min-height: 150rpx;
}
.recognize-actions {
  gap: 12rpx;
  margin-top: 18rpx;
  flex-wrap: wrap;
}
.recognize-actions .btn {
  flex: 1;
  min-width: 180rpx;
}
.chat-card {
  margin-top: 20rpx;
}
.chat-head {
  margin-bottom: 14rpx;
}
.chat-hint {
  display: block;
  margin-bottom: 10rpx;
}
.empty-line {
  padding: 16rpx 0;
  font-size: 24rpx;
  color: var(--pencil);
}
.turn-item {
  display: flex;
  margin: 14rpx 0;
}
.turn-item.student {
  justify-content: flex-end;
}
.turn-bubble {
  max-width: 82%;
  padding: 18rpx 20rpx;
  border-radius: 22rpx;
  background: var(--paper);
  border: 2rpx solid var(--line);
}
.turn-item.student .turn-bubble {
  background: var(--mint-soft);
  border-color: #c9e7dc;
}
.turn-who {
  display: block;
  font-size: 21rpx;
  color: var(--pencil);
  margin-bottom: 6rpx;
}
.turn-content {
  display: block;
  font-size: 27rpx;
  line-height: 1.7;
  white-space: pre-wrap;
}
.turn-foot {
  display: flex;
  align-items: center;
  gap: 14rpx;
  margin-top: 8rpx;
}
.audio-btn {
  font-size: 22rpx;
  color: var(--mint-deep);
  padding: 0;
}
.voice-confirm {
  margin-top: 14rpx;
  padding: 18rpx;
  background: var(--sticky-soft);
  border-radius: 18rpx;
}
.voice-confirm .input {
  margin: 10rpx 0;
}
.voice-confirm .row {
  gap: 12rpx;
}
.chat-input {
  display: flex;
  align-items: center;
  gap: 10rpx;
  margin-top: 18rpx;
}
.chat-input .input {
  height: 72rpx;
  flex: 1;
}
.voice-btn {
  width: 74rpx;
  height: 72rpx;
  border-radius: 20rpx;
  background: var(--paper);
  border: 2rpx solid var(--line-strong);
  font-size: 30rpx;
}
.voice-btn.recording {
  background: var(--red-soft);
  border-color: var(--red);
}
.ended-note {
  padding: 18rpx 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.end-btn {
  margin-top: 18rpx;
}
</style>

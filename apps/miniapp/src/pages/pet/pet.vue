<template>
  <view class="page pet-page">
    <view v-if="loading" class="card loading-card">
      <text class="muted">正在叫宠物过来…</text>
    </view>

    <template v-else-if="!pet">
      <view class="card adopt-card">
        <PetAvatar size="md" />
        <text class="h2 kaiti center adopt-title">领养萌宠</text>
        <text class="small muted center adopt-sub">完成学习任务攒积分，喂它一点点长大。</text>
        <input
          v-model="adoptName"
          class="input adopt-input"
          maxlength="50"
          :placeholder="'给宠物起个名字（默认' + defaultName + '）'"
        />
        <button class="btn btn-red btn-block" :loading="saving" :disabled="saving" @tap="adopt">
          领养萌宠
        </button>
      </view>
    </template>

    <template v-else>
      <view class="card pet-scene">
        <view class="stage-row">
          <text class="chip" :class="isMaxStage ? 'chip-gold' : 'chip-sticky'">{{ pet.stage_name }}</text>
          <text class="chip" :class="isMaxStage ? 'chip-gold' : 'chip-mint'">
            {{ isMaxStage ? '已满级' : '成长值只增不减' }}
          </text>
        </view>

        <PetAvatar
          size="lg"
          :stage="pet.stage"
          :image-path="stageAssetPath"
          :accessory-path="accessoryPath"
          :bounce="bouncing"
        />
        <text class="pet-name">{{ pet.name }}</text>

        <view class="pet-status">
          <view class="ps-cell">
            <text class="ps-k">成长值</text>
            <text class="ps-v">
              {{ pet.growth_value }}
              <text class="ps-sub"> / {{ pet.next_stage_threshold ?? '满级' }}</text>
            </text>
          </view>
          <view class="ps-cell">
            <text class="ps-k">我的积分</text>
            <text class="ps-v">{{ pet.points_balance }}</text>
          </view>
        </view>

        <!-- 生长线 -->
        <view class="growth">
          <view class="nodes">
            <view class="nodes-track"></view>
            <view class="nodes-fill" :style="{ width: nodesFillWidth + '%' }"></view>
            <view
              v-for="(label, index) in STAGE_LABELS"
              :key="label"
              class="node"
              :class="{ done: index + 1 < pet.stage, cur: index + 1 === pet.stage }"
            >
              <view class="dot"></view>
              <text class="node-label">{{ label }}</text>
            </view>
          </view>
          <view class="bar growth-bar" :class="{ full: isMaxStage }">
            <view class="bar-inner growth-bar-inner" :style="{ width: growthPercent + '%' }"></view>
          </view>
          <text class="small muted growth-hint">{{ growthHint }}</text>
        </view>

        <view class="pet-actions">
          <button
            class="btn btn-soft pet-btn"
            :loading="saving"
            :disabled="saving"
            @tap="doAction('feed')"
          >
            喂一颗糖 · {{ pet.feed_points_cost }} 积分
          </button>
          <button class="btn btn-ghost pet-btn" :disabled="saving" @tap="doAction('touch')">
            摸摸头
          </button>
        </view>
      </view>

      <view class="section-head">
        <text class="h2 kaiti">换装</text>
        <text class="small muted">{{ skins.length }} 套</text>
      </view>
      <view class="skin-row">
        <view
          v-for="skin in skins"
          :key="skin.id"
          class="skin-opt"
          :class="{ sel: pet.pet_skin_id === skin.id }"
          @tap="changeSkin(skin)"
        >
          <PetAvatar
            size="sm"
            :stage="pet.stage"
            :image-path="skinStageAsset(skin)"
            :accessory-path="skin.asset_path || null"
          />
          <text class="skin-name">{{ skin.name }}</text>
        </view>
      </view>

      <view class="section-head">
        <text class="h2 kaiti">任务徽章</text>
        <text class="small muted">{{ claimedCount }} / {{ badges.length }}</text>
      </view>
      <view class="badge-grid">
        <view
          v-for="badge in badges"
          :key="badge.id"
          class="badge-card"
          :class="{ claimed: badge.status === 'claimed' }"
        >
          <text class="badge-name">{{ badge.name }}</text>
          <text class="small muted badge-desc">{{ badge.description }}</text>
          <text class="badge-reward">+{{ badge.reward_points }} 积分</text>
          <button v-if="badge.claimable" class="btn btn-sm btn-red" @tap="claimBadge(badge)">
            领取
          </button>
          <text v-else-if="badge.status === 'claimed'" class="chip chip-mint">已领取</text>
          <text v-else class="chip">未达成</text>
        </view>
      </view>

      <text class="foot-note">宠物只会一点点长大，没有饥饿和掉级，放心学习。</text>
    </template>

    <!-- 进化动效 -->
    <view v-if="evo" class="evo-mask">
      <view class="evo-card">
        <view class="evo-ring"></view>
        <view class="evo-body">
          <text class="evo-title">进 化 啦</text>
          <text class="evo-name kaiti">{{ evo.name }}</text>
          <text class="evo-stage">{{ stageLabel(evo.from) }} → {{ stageLabel(evo.to) }}</text>
          <view class="evo-pet">
            <PetAvatar
              size="lg"
              :stage="evo.to"
              :image-path="evo.imagePath"
              :accessory-path="evo.accessoryPath"
            />
          </view>
          <button class="btn btn-block evo-btn" :disabled="!evoReady" @tap="closeEvolution">
            太好啦
          </button>
          <text v-if="!evoReady" class="evo-tip">先看看新模样…</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, onUnmounted, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import PetAvatar from '../../components/PetAvatar.vue'
import { api, type BadgeItem, type Pet, type PetSkin } from '../../services/api'
import { isApiCode } from '../../services/request'
import { currentChild, ensureSession } from '../../stores/session'
import { newIdempotencyKey, percent, toast, toastError } from '../../utils/format'

/** 生长线三节点文案 */
const STAGE_LABELS = ['幼年', '成年', '完全体'] as const

interface EvolutionState {
  name: string
  from: number
  to: number
  imagePath: string | null
  accessoryPath: string | null
}

const pet = ref<Pet | null>(null)
const skins = ref<PetSkin[]>([])
const badges = ref<BadgeItem[]>([])
const loading = ref(true)
const saving = ref(false)
const bouncing = ref(false)
const adoptName = ref('')
const defaultName = ref('宠物')
const evo = ref<EvolutionState | null>(null)
const evoReady = ref(false)
let evoTimer: ReturnType<typeof setTimeout> | null = null
let bounceTimer: ReturnType<typeof setTimeout> | null = null

const stageAssetPath = computed<string | null>(() => pet.value?.stage_asset_path || null)
const accessoryPath = computed<string | null>(() => pet.value?.accessory_path || null)
const isMaxStage = computed(() => !pet.value || !pet.value.next_stage_threshold)
const growthPercent = computed(() => {
  if (!pet.value) return 0
  if (!pet.value.next_stage_threshold) return 100
  return percent(pet.value.growth_value, pet.value.next_stage_threshold)
})
const growthHint = computed(() => {
  if (!pet.value) return ''
  if (!pet.value.next_stage_threshold) return `${pet.value.name}已经是完全体啦。`
  const remain = Math.max(0, pet.value.next_stage_threshold - pet.value.growth_value)
  return `再获得 ${remain} 成长值，就要进入${stageLabel((pet.value.stage || 1) + 1)}啦。`
})
const nodesFillWidth = computed(() => {
  const stage = Math.min(3, Math.max(1, pet.value?.stage || 1))
  return stage >= 3 ? 66.667 : stage === 2 ? 33.333 : 0
})
const claimedCount = computed(
  () => badges.value.filter((badge) => badge.status === 'claimed').length,
)

function stageLabel(stage: number): string {
  return STAGE_LABELS[stage - 1] || '完全体'
}

function skinStageAsset(skin: PetSkin): string | null {
  const map = skin.stage_assets as Record<string, string> | undefined
  if (!map) return null
  return map[String(Math.min(3, Math.max(1, pet.value?.stage || 1)))] || null
}

function bounce() {
  bouncing.value = false
  if (bounceTimer) clearTimeout(bounceTimer)
  // 先落回 false 再置 true，确保同一帧内也能重播动画
  bounceTimer = setTimeout(() => {
    bouncing.value = true
    bounceTimer = setTimeout(() => {
      bouncing.value = false
    }, 600)
  }, 20)
}

function showEvolution(from: number, result: Pet) {
  evo.value = {
    name: result.name,
    from,
    to: result.stage,
    imagePath: result.stage_asset_path || null,
    accessoryPath: result.accessory_path || null,
  }
  evoReady.value = false
  if (evoTimer) clearTimeout(evoTimer)
  evoTimer = setTimeout(() => {
    evoReady.value = true
  }, 2000)
}

function closeEvolution() {
  if (!evoReady.value) return
  evo.value = null
  if (evoTimer) {
    clearTimeout(evoTimer)
    evoTimer = null
  }
}

async function load() {
  loading.value = true
  try {
    await ensureSession()
    const child = currentChild()
    if (!child) {
      pet.value = null
      return
    }

    const [skinsData, badgesData] = await Promise.all([
      api.petSkins(child.id),
      api.badges(child.id),
    ])
    skins.value = skinsData.items
    defaultName.value = skinsData.default_name || '宠物'
    badges.value = badgesData.items

    try {
      pet.value = await api.pet(child.id)
    } catch (error) {
      if (isApiCode(error, 'PET_NOT_ADOPTED')) {
        pet.value = null
      } else {
        throw error
      }
    }
  } catch (error) {
    toastError(error)
  } finally {
    loading.value = false
  }
}

async function adopt() {
  const child = currentChild()
  if (!child || saving.value) return
  saving.value = true
  try {
    pet.value = await api.adoptPet(child.id, adoptName.value.trim())
    toast(`${pet.value.name}已到家`, 'success')
    bounce()
  } catch (error) {
    toastError(error)
  } finally {
    saving.value = false
  }
}

async function doAction(action: 'feed' | 'touch') {
  const child = currentChild()
  if (!child || saving.value) return
  const stageBefore = pet.value?.stage || 1
  saving.value = true
  try {
    const result = await api.petAction(child.id, { action_type: action })
    pet.value = result.pet
    bounce()
    toast(`成长 +${result.growth_delta}`, 'success')
    if (result.pet.stage > stageBefore) {
      showEvolution(stageBefore, result.pet)
    }
    const badgeData = await api.badges(child.id)
    badges.value = badgeData.items
  } catch (error) {
    toastError(error)
  } finally {
    saving.value = false
  }
}

async function changeSkin(skin: PetSkin) {
  const child = currentChild()
  if (!child || saving.value || pet.value?.pet_skin_id === skin.id) return
  saving.value = true
  try {
    const result = await api.petAction(child.id, {
      action_type: 'skin',
      pet_skin_id: skin.id,
    })
    pet.value = result.pet
    toast(`换上${skin.name}`, 'success')
  } catch (error) {
    toastError(error)
  } finally {
    saving.value = false
  }
}

async function claimBadge(badge: BadgeItem) {
  const child = currentChild()
  if (!child) return
  try {
    const result = await api.claimBadge(
      child.id,
      badge.id,
      newIdempotencyKey('badge'),
    )
    toast(`积分 +${result.points_granted}`, 'success')
    const [badgeData, petData] = await Promise.all([
      api.badges(child.id),
      api.pet(child.id),
    ])
    badges.value = badgeData.items
    pet.value = petData
  } catch (error) {
    toastError(error)
  }
}

onUnmounted(() => {
  if (evoTimer) clearTimeout(evoTimer)
  if (bounceTimer) clearTimeout(bounceTimer)
})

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

.adopt-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 14rpx;
  padding: 40rpx 30rpx;
}
.adopt-title {
  margin-top: 6rpx;
}
.adopt-sub {
  line-height: 1.6;
}
.adopt-input {
  margin-top: 12rpx;
  text-align: center;
}
.adopt-card .btn {
  margin-top: 8rpx;
}

.pet-scene {
  display: flex;
  flex-direction: column;
  align-items: center;
  background: linear-gradient(180deg, #fffdf6 0%, #f6efdd 100%);
  padding-top: 24rpx;
}
.stage-row {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.chip-gold {
  background: #fdf0cf;
  color: #8a6413;
  font-weight: 700;
}
.pet-name {
  margin-top: 4rpx;
  font-family: "KaiTi", "STKaiti", serif;
  font-size: 38rpx;
  font-weight: 800;
}
.pet-status {
  width: 100%;
  display: flex;
  gap: 18rpx;
  margin-top: 18rpx;
}
.ps-cell {
  flex: 1;
  background: rgba(255, 253, 246, 0.85);
  border: 2rpx solid var(--line);
  border-radius: 20rpx;
  padding: 16rpx 20rpx;
}
.ps-k {
  display: block;
  font-size: 22rpx;
  color: var(--pencil);
}
.ps-v {
  display: block;
  margin-top: 4rpx;
  font-size: 34rpx;
  font-weight: 800;
}
.ps-sub {
  font-size: 22rpx;
  color: var(--pencil);
  font-weight: 500;
}

/* 生长线 */
.growth {
  width: 100%;
  margin-top: 18rpx;
}
.nodes {
  position: relative;
  display: flex;
  margin-bottom: 10rpx;
}
.nodes-track {
  position: absolute;
  left: 16.667%;
  right: 16.667%;
  top: 15rpx;
  height: 4rpx;
  background: var(--line);
  border-radius: 2rpx;
}
.nodes-fill {
  position: absolute;
  left: 16.667%;
  top: 15rpx;
  height: 4rpx;
  background: var(--mint);
  border-radius: 2rpx;
  transition: width 0.4s;
}
.node {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  position: relative;
  z-index: 1;
}
.dot {
  width: 26rpx;
  height: 26rpx;
  border-radius: 50%;
  background: #e8e0cb;
  border: 4rpx solid var(--paper-2);
  box-shadow: 0 0 0 2rpx var(--line);
  transition: all 0.3s;
  box-sizing: content-box;
}
.node.done .dot {
  background: var(--mint);
  box-shadow: 0 0 0 2rpx var(--mint);
}
.node.cur .dot {
  background: var(--sticky);
  box-shadow: 0 0 0 8rpx rgba(232, 178, 58, 0.22);
  transform: scale(1.12);
}
.node-label {
  margin-top: 8rpx;
  font-size: 22rpx;
  color: var(--pencil);
}
.node.done .node-label,
.node.cur .node-label {
  color: var(--ink);
  font-weight: 700;
}
.growth-bar {
  width: 100%;
}
.growth-bar.full .growth-bar-inner {
  background: linear-gradient(90deg, #f0c65a, #e8b23a);
}
.growth-hint {
  display: block;
  width: 100%;
  margin-top: 10rpx;
}

.pet-actions {
  width: 100%;
  display: flex;
  gap: 16rpx;
  margin-top: 22rpx;
}
.pet-btn {
  flex: 1;
  padding: 0 12rpx;
  font-size: 27rpx;
}

.skin-row {
  display: flex;
  gap: 16rpx;
}
.skin-opt {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8rpx;
  padding: 16rpx 8rpx 18rpx;
  border-radius: 22rpx;
  border: 2rpx solid var(--line);
  background: var(--paper-2);
}
.skin-opt.sel {
  border-color: var(--mint);
  background: var(--mint-soft);
}
.skin-name {
  font-size: 26rpx;
  font-weight: 700;
}

.badge-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
}
.badge-card {
  width: calc(50% - 8rpx);
  background: var(--paper-2);
  border: 2rpx solid var(--line);
  border-radius: 24rpx;
  padding: 20rpx;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6rpx;
}
.badge-card.claimed {
  background: var(--mint-soft);
  border-color: #c9e7dc;
}
.badge-name {
  font-size: 28rpx;
  font-weight: 800;
}
.badge-desc {
  line-height: 1.5;
}
.badge-reward {
  font-size: 23rpx;
  color: var(--red-deep);
  font-weight: 700;
}
.badge-card .btn,
.badge-card .chip {
  margin-top: 8rpx;
}

/* 进化弹层 */
.evo-mask {
  position: fixed;
  left: 0;
  right: 0;
  top: 0;
  bottom: 0;
  z-index: 95;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40rpx;
  background: rgba(28, 33, 30, 0.5);
  animation: evo-fade 0.28s ease;
}
@keyframes evo-fade {
  from { opacity: 0; }
  to { opacity: 1; }
}
.evo-card {
  position: relative;
  width: 100%;
  max-width: 620rpx;
  border-radius: 40rpx;
  padding: 36rpx 30rpx 30rpx;
  overflow: hidden;
  background: radial-gradient(circle at 50% 34%, #fffdf6 0%, #fbf0cd 100%);
  border: 2rpx solid #f0dfaf;
  box-shadow: 0 24rpx 60rpx rgba(0, 0, 0, 0.22);
  animation: evo-pop 0.38s ease;
}
@keyframes evo-pop {
  0% { transform: scale(0.92); opacity: 0; }
  100% { transform: scale(1); opacity: 1; }
}
.evo-ring {
  position: absolute;
  left: 50%;
  top: 170rpx;
  width: 460rpx;
  height: 460rpx;
  margin-left: -230rpx;
  border-radius: 50%;
  border: 4rpx dashed rgba(232, 178, 58, 0.5);
  animation: evo-spin 9s linear infinite;
}
@keyframes evo-spin {
  to { transform: rotate(360deg); }
}
.evo-body {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: center;
}
.evo-title {
  font-size: 24rpx;
  letter-spacing: 10rpx;
  color: #8a6413;
  font-weight: 800;
}
.evo-name {
  margin-top: 8rpx;
  font-size: 46rpx;
  font-weight: 800;
}
.evo-stage {
  margin-top: 4rpx;
  font-size: 26rpx;
  color: #7a6f52;
}
.evo-pet {
  margin-top: 8rpx;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  animation: evo-pet-pop 0.8s cubic-bezier(0.2, 1.5, 0.4, 1);
}
@keyframes evo-pet-pop {
  0% { transform: scale(0.4); opacity: 0; }
  55% { transform: scale(1.12); }
  100% { transform: scale(1); opacity: 1; }
}
.evo-btn {
  width: 360rpx;
  margin-top: 22rpx;
  background: linear-gradient(180deg, #f3c860, #e0a52c);
  color: #5c3d05;
  border: 2rpx solid #d29b28;
}
.evo-tip {
  margin-top: 12rpx;
  font-size: 22rpx;
  color: var(--pencil);
}
</style>
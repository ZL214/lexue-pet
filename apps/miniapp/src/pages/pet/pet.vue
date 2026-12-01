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
          <text class="chip chip-sticky">{{ pet.stage_name }}</text>
          <text class="small muted">成长值只增不减</text>
        </view>

        <PetAvatar
          size="lg"
          :stage="pet.stage"
          :skin-code="pet.skin_code"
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

        <view class="bar growth-bar"><view class="bar-inner" :style="{ width: growthPercent + '%' }"></view></view>
        <text class="small muted growth-hint">{{ growthHint }}</text>

        <view class="pet-actions">
          <button
            class="btn btn-red pet-btn"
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
          <view class="skin-dot" :class="'skin-' + skin.code"></view>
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
  </view>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import PetAvatar from '../../components/PetAvatar.vue'
import { api, type BadgeItem, type Pet, type PetSkin } from '../../services/api'
import { isApiCode } from '../../services/request'
import { currentChild, ensureSession } from '../../stores/session'
import {
  STAGE_NAMES,
  newIdempotencyKey,
  percent,
  toast,
  toastError,
} from '../../utils/format'

const pet = ref<Pet | null>(null)
const skins = ref<PetSkin[]>([])
const badges = ref<BadgeItem[]>([])
const loading = ref(true)
const saving = ref(false)
const bouncing = ref(false)
const adoptName = ref('')
const defaultName = ref('宠物')

const growthPercent = computed(() => {
  if (!pet.value) return 0
  if (!pet.value.next_stage_threshold) return 100
  return percent(pet.value.growth_value, pet.value.next_stage_threshold)
})
const growthHint = computed(() => {
  if (!pet.value) return ''
  if (!pet.value.next_stage_threshold) return `${pet.value.name}已经长大啦。`
  const remain = Math.max(0, pet.value.next_stage_threshold - pet.value.growth_value)
  return `再获得 ${remain} 成长值，就要进入${nextStageName.value}啦。`
})
const nextStageName = computed(() => {
  const next = (pet.value?.stage || 1) + 1
  return STAGE_NAMES[next] || '新阶段'
})
const claimedCount = computed(
  () => badges.value.filter((badge) => badge.status === 'claimed').length,
)

function bounce() {
  bouncing.value = true
  setTimeout(() => {
    bouncing.value = false
  }, 600)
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
  saving.value = true
  try {
    const result = await api.petAction(child.id, { action_type: action })
    pet.value = result.pet
    bounce()
    toast(`成长 +${result.growth_delta}`, 'success')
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
.growth-bar {
  width: 100%;
  margin-top: 18rpx;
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
  display: flex;
  align-items: center;
  gap: 12rpx;
  padding: 18rpx 20rpx;
  border-radius: 22rpx;
  border: 2rpx solid var(--line);
  background: var(--paper-2);
}
.skin-opt.sel {
  border-color: var(--mint);
  background: var(--mint-soft);
}
.skin-dot {
  width: 46rpx;
  height: 46rpx;
  border-radius: 14rpx;
  background: #ffd9a8;
  border: 2rpx solid #de8b37;
}
.skin-dot.skin-scarf {
  background: #1e9c7b;
  border-color: #157a5f;
}
.skin-name {
  font-size: 27rpx;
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
</style>

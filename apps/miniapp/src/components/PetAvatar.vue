<template>
  <view class="pet-wrap" :class="['size-' + size, { 'is-bounce': bounce }]">
    <!-- 阶段位图（512 画布，aspectFit） -->
    <view v-if="petSrc && !loadFailed" class="pet-stage">
      <image class="pet-img" :src="petSrc" mode="aspectFit" @error="onPetError" />
      <!-- 配饰叠加层：z-index 必须高于宠物图 -->
      <image
        v-if="accSrc && accStyle && !accFailed"
        class="pet-acc"
        :src="accSrc"
        mode="aspectFit"
        :style="accStyle"
        @error="onAccError"
      />
    </view>

    <!-- 降级：无素材 / 素材加载失败时回落到 CSS 团子 -->
    <view v-else class="pet">
      <view class="ear left"></view>
      <view class="ear right"></view>
      <view class="head">
        <view class="eye left"></view>
        <view class="eye right"></view>
        <view class="blush left"></view>
        <view class="blush right"></view>
        <view class="nose"></view>
        <view class="mouth"></view>
      </view>
      <view v-if="hasScarf" class="scarf"></view>
      <view class="shadow"></view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'

const props = withDefaults(
  defineProps<{
    stage?: number
    imagePath?: string | null
    accessoryPath?: string | null
    size?: 'sm' | 'md' | 'lg'
    bounce?: boolean
  }>(),
  { stage: 1, imagePath: null, accessoryPath: null, size: 'md', bounce: false },
)

/** 配饰锚点：[中心x, 顶部y, 宽度]，相对宠物图 512 画布 */
const ACC_POS: Record<string, Record<number, [number, number, number]>> = {
  halo: {
    1: [0.5, 0.1, 0.3],
    2: [0.5, 0.055, 0.25],
    3: [0.43, 0.055, 0.21],
  },
}

/**
 * 配饰素材的 高/宽 比例。
 * uni-app 的 <image> 不给 height 时会用默认高度（实测 240px）把图拉长，
 * 所以必须按素材真实比例显式算出高度，不能只给 width。
 */
const ACC_RATIO: Record<string, number> = {
  halo: 90 / 256,
}

const loadFailed = ref(false)
const accFailed = ref(false)

/** "pets/dragon/s2.png" -> "/static/pets/dragon/s2.png"；空字符串 / null 视为无 */
function resolveAsset(path?: string | null): string | null {
  if (!path) return null
  const raw = String(path).trim()
  if (!raw) return null
  if (/^(https?:)?\/\//.test(raw) || raw.startsWith('data:')) return raw
  const clean = raw.replace(/^\/+/, '')
  if (clean.startsWith('static/')) return `/${clean}`
  return `/static/${clean}`
}

const stageKey = computed<1 | 2 | 3>(() => {
  const n = Math.round(Number(props.stage) || 1)
  return (n === 3 ? 3 : n === 2 ? 2 : 1) as 1 | 2 | 3
})

const petSrc = computed(() => resolveAsset(props.imagePath))
const accSrc = computed(() => resolveAsset(props.accessoryPath))

/** 降级团子：配饰路径含 scarf 时仍能穿上围巾 */
const hasScarf = computed(() => String(props.accessoryPath || '').toLowerCase().includes('scarf'))

/** 配饰 code 从路径判断：路径含 halo 即用 halo 锚点 */
const accCode = computed(() => {
  const raw = props.accessoryPath
  if (!raw) return null
  const lower = String(raw).toLowerCase()
  if (lower.includes('halo')) return 'halo'
  return null
})

const accStyle = computed(() => {
  const code = accCode.value
  if (!code) return ''
  const table = ACC_POS[code]
  if (!table) return ''
  const pos = table[stageKey.value]
  if (!pos) return ''
  const ratio = ACC_RATIO[code] ?? 1
  return `left:${(pos[0] * 100).toFixed(2)}%;top:${(pos[1] * 100).toFixed(2)}%;width:${(
    pos[2] * 100
  ).toFixed(2)}%;height:${(pos[2] * ratio * 100).toFixed(2)}%;`
})

function onPetError() {
  loadFailed.value = true
}

function onAccError() {
  accFailed.value = true
}

// 换素材 / 换阶段后重新给一次机会
watch(
  () => props.imagePath,
  () => {
    loadFailed.value = false
  },
)
watch(
  () => props.accessoryPath,
  () => {
    accFailed.value = false
  },
)
</script>

<style scoped>
.pet-wrap {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}
.size-sm { width: 150rpx; height: 150rpx; --pet-scale: 0.5; }
.size-md { width: 300rpx; height: 300rpx; --pet-scale: 1; }
.size-lg { width: 430rpx; height: 430rpx; --pet-scale: 1.42; }

.is-bounce {
  animation: pet-bounce 0.55s ease;
}
@keyframes pet-bounce {
  0%, 100% { transform: translateY(0); }
  40% { transform: translateY(-18rpx); }
  70% { transform: translateY(-6rpx); }
}

/* 阶段位图舞台：与 512 画布等比的方形区域 */
.pet-stage {
  position: relative;
  width: 100%;
  height: 100%;
}
.pet-img {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  height: 100%;
  z-index: 1;
  animation: pet-breathe 3.4s ease-in-out infinite;
}
@keyframes pet-breathe {
  0%, 100% { transform: translateY(0) scale(1); }
  50% { transform: translateY(-5px) scale(1.015); }
}

/* 配饰（离体叠加），z-index 高于宠物图 */
.pet-acc {
  position: absolute;
  z-index: 2;
  transform: translateX(-50%);
  pointer-events: none;
}

/* ---- 以下为降级用的 CSS 团子，保留 ---- */
.pet {
  position: absolute;
  left: 50%;
  top: 50%;
  width: 300rpx;
  height: 300rpx;
  margin-left: -150rpx;
  margin-top: -150rpx;
  transform: scale(var(--pet-scale, 1));
  transform-origin: center;
}

.shadow {
  position: absolute;
  left: 50%;
  bottom: 4rpx;
  width: 190rpx;
  height: 28rpx;
  margin-left: -95rpx;
  background: rgba(90, 72, 40, 0.18);
  border-radius: 50%;
}

.ear {
  position: absolute;
  top: 22rpx;
  width: 0;
  height: 0;
  border-left: 32rpx solid transparent;
  border-right: 32rpx solid transparent;
  border-bottom: 76rpx solid #f2a758;
}
.ear.left { left: 56rpx; transform: rotate(-16deg); }
.ear.right { right: 56rpx; transform: rotate(16deg); }

.head {
  position: absolute;
  left: 50%;
  top: 72rpx;
  width: 222rpx;
  height: 202rpx;
  margin-left: -111rpx;
  border-radius: 50%;
  background: linear-gradient(180deg, #ffd9a8, #f2a758);
  border: 4rpx solid #de8b37;
}

.eye {
  position: absolute;
  top: 76rpx;
  width: 22rpx;
  height: 30rpx;
  background: #2b2a25;
  border-radius: 50%;
}
.eye.left { left: 54rpx; }
.eye.right { right: 54rpx; }
.eye::after {
  content: '';
  position: absolute;
  left: 6rpx;
  top: 6rpx;
  width: 8rpx;
  height: 8rpx;
  background: #fffdf6;
  border-radius: 50%;
}

.blush {
  position: absolute;
  top: 118rpx;
  width: 32rpx;
  height: 18rpx;
  background: rgba(240, 141, 130, 0.55);
  border-radius: 50%;
}
.blush.left { left: 28rpx; }
.blush.right { right: 28rpx; }

.nose {
  position: absolute;
  left: 50%;
  top: 112rpx;
  width: 18rpx;
  height: 14rpx;
  margin-left: -9rpx;
  background: #b4503a;
  border-radius: 50% 50% 60% 60%;
}

.mouth {
  position: absolute;
  left: 50%;
  top: 126rpx;
  width: 40rpx;
  height: 20rpx;
  margin-left: -20rpx;
  border-bottom: 4rpx solid #b4503a;
  border-radius: 0 0 40rpx 40rpx;
}

.scarf {
  position: absolute;
  left: 50%;
  top: 208rpx;
  width: 184rpx;
  height: 36rpx;
  margin-left: -92rpx;
  background: #1e9c7b;
  border: 3rpx solid #157a5f;
  border-radius: 18rpx;
}
.scarf::after {
  content: '';
  position: absolute;
  right: 16rpx;
  top: 24rpx;
  width: 34rpx;
  height: 58rpx;
  background: #1e9c7b;
  border: 3rpx solid #157a5f;
  border-radius: 10rpx;
  transform: rotate(-10deg);
}
</style>
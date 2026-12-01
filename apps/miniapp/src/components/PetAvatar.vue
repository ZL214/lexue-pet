<template>
  <view class="pet-wrap" :class="['size-' + size, { bounce: bounce }]">
    <view class="pet">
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
      <view v-if="skinCode === 'scarf'" class="scarf"></view>
      <view class="shadow"></view>
    </view>
  </view>
</template>

<script setup lang="ts">
withDefaults(
  defineProps<{
    stage?: number
    skinCode?: string | null
    size?: 'sm' | 'md' | 'lg'
    bounce?: boolean
  }>(),
  { stage: 1, skinCode: null, size: 'md', bounce: false },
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

.bounce {
  animation: pet-bounce 0.55s ease;
}
@keyframes pet-bounce {
  0%, 100% { transform: translateY(0); }
  40% { transform: translateY(-18rpx); }
  70% { transform: translateY(-6rpx); }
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

<script setup lang="ts">
import { onLaunch } from '@dcloudio/uni-app'
import { ensureSession } from './stores/session'

onLaunch(() => {
  ensureSession().catch(() => {})
})
</script>

<style>
page {
  --paper: #FBF6E9;
  --paper-2: #FFFDF6;
  --ink: #233037;
  --ink-2: #45534F;
  --pencil: #8B8375;
  --line: #E7DDC9;
  --line-strong: #D8CCB2;
  --red: #D5452F;
  --red-deep: #AE3220;
  --red-soft: #FBEAE5;
  --mint: #1E9C7B;
  --mint-deep: #157A5F;
  --mint-soft: #E3F3EC;
  --sticky: #F6C64B;
  --sticky-soft: #FCEEC7;
  --blue-soft: #E8F0F7;
  background: var(--paper);
  color: var(--ink);
  font-family: "PingFang SC", "Microsoft YaHei", "Hiragino Sans GB", sans-serif;
  font-size: 28rpx;
}

view, text, button, input, textarea, scroll-view {
  box-sizing: border-box;
}

button {
  margin: 0;
  padding: 0;
  line-height: normal;
  background: transparent;
  border-radius: 0;
  font-size: inherit;
  color: inherit;
}
button::after {
  border: none;
}

.page {
  min-height: 100vh;
  padding: 24rpx 28rpx 48rpx;
}

.card {
  background: var(--paper-2);
  border: 2rpx solid var(--line);
  border-radius: 32rpx;
  padding: 28rpx;
  box-shadow: 0 12rpx 28rpx rgba(52, 45, 30, 0.08);
}
.card + .card {
  margin-top: 20rpx;
}

.kaiti {
  font-family: "KaiTi", "STKaiti", "Kaiti SC", "FangSong", serif;
  letter-spacing: 0.02em;
}
.muted { color: var(--pencil); }
.small { font-size: 24rpx; }
.h1 { font-size: 42rpx; font-weight: 800; line-height: 1.25; }
.h2 { font-size: 32rpx; font-weight: 800; }
.h3 { font-size: 30rpx; font-weight: 700; }
.row { display: flex; align-items: center; }
.spread { display: flex; align-items: center; justify-content: space-between; }
.grow { flex: 1; min-width: 0; }
.center { text-align: center; }

.btn {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 84rpx;
  padding: 0 36rpx;
  border-radius: 42rpx;
  font-size: 30rpx;
  font-weight: 700;
  border: 2rpx solid transparent;
}
.btn-red { background: var(--red); color: #fff; }
.btn-mint { background: var(--mint); color: #fff; }
.btn-soft { background: var(--mint-soft); color: var(--mint-deep); }
.btn-ghost { background: transparent; border-color: var(--line-strong); color: var(--ink-2); }
.btn-sm { height: 64rpx; padding: 0 28rpx; border-radius: 32rpx; font-size: 25rpx; }
.btn-block { width: 100%; }
.btn[disabled] { opacity: 0.45; }

.chip {
  display: inline-flex;
  align-items: center;
  padding: 6rpx 18rpx;
  border-radius: 999rpx;
  background: rgba(35, 48, 55, 0.06);
  color: var(--ink-2);
  font-size: 22rpx;
}
.chip-red { background: var(--red-soft); color: var(--red-deep); }
.chip-mint { background: var(--mint-soft); color: var(--mint-deep); }
.chip-sticky { background: var(--sticky-soft); color: #8A6413; }

.bar {
  height: 18rpx;
  background: #EFE7D6;
  border-radius: 9rpx;
  overflow: hidden;
}
.bar-inner {
  display: block;
  height: 100%;
  background: linear-gradient(90deg, #1E9C7B, #5CC9A7);
  border-radius: 9rpx;
  transition: width 0.3s;
}

.input {
  width: 100%;
  height: 82rpx;
  padding: 0 24rpx;
  background: var(--paper);
  border: 2rpx solid var(--line-strong);
  border-radius: 20rpx;
  font-size: 30rpx;
}
.textarea {
  width: 100%;
  min-height: 160rpx;
  padding: 20rpx 24rpx;
  background: var(--paper);
  border: 2rpx solid var(--line-strong);
  border-radius: 20rpx;
  font-size: 28rpx;
}

.field { margin-top: 20rpx; }
.field-label { display: block; font-size: 24rpx; color: var(--pencil); margin-bottom: 10rpx; }

.topline {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 18rpx;
}
.date-line { font-size: 24rpx; color: var(--pencil); }
.points-pill {
  display: flex;
  align-items: center;
  gap: 8rpx;
  padding: 8rpx 20rpx;
  border-radius: 999rpx;
  background: var(--sticky-soft);
  color: #7A5A12;
  font-weight: 700;
  font-size: 26rpx;
}
.points-pill .star { color: var(--red); font-size: 24rpx; }
.points-pill .unit { font-size: 22rpx; font-weight: 400; }

.foot-note {
  display: block;
  margin-top: 22rpx;
  text-align: center;
  font-size: 22rpx;
  color: var(--pencil);
  line-height: 1.6;
}
.section-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin: 32rpx 4rpx 16rpx;
}

.modal-mask {
  position: fixed;
  left: 0;
  right: 0;
  top: 0;
  bottom: 0;
  background: rgba(28, 33, 30, 0.45);
  z-index: 90;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40rpx;
}
.modal-card {
  width: 100%;
  max-height: 76vh;
  background: var(--paper-2);
  border-radius: 32rpx;
  padding: 30rpx;
  box-shadow: 0 24rpx 60rpx rgba(0, 0, 0, 0.2);
  display: flex;
  flex-direction: column;
}
.modal-close {
  font-size: 24rpx;
  color: var(--pencil);
  padding: 8rpx 12rpx;
}
.modal-body {
  margin-top: 20rpx;
  max-height: 56vh;
}
</style>

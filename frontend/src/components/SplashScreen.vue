<template>
  <div v-if="visible" class="splash-screen">
    <video v-if="hasVideo"
           ref="videoEl"
           class="splash-video"
           :src="videoSrc"
           autoplay
           muted
           playsinline
           preload="auto"
           @ended="finish"
           @error="onVideoError" />

    <!-- 无 splash.mp4 时的内置兜底动画 -->
    <div v-else class="splash-fallback">
      <div class="fb-logo">🎯</div>
      <div class="fb-title">Campus OS</div>
      <div class="fb-sub">任务管理系统</div>
    </div>

    <button class="skip-btn" @click="finish">跳过 <span class="skip-count">{{ countdown }}</span></button>
    <div class="skip-bar"><div class="skip-bar-fill" :style="{ width: progress + '%' }"></div></div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'

const props = defineProps({
  maxSeconds: { type: Number, default: 5 }   // 没有视频时展示时长
})
const emit = defineEmits(['done'])

const visible = ref(true)
const hasVideo = ref(false)
const videoEl = ref(null)
const videoSrc = '/splash.mp4'
const countdown = ref(props.maxSeconds)

const DURATION_MS = props.maxSeconds * 1000
const startAt = Date.now()
let timer = null
let finished = false

const progress = computed(() => {
  const elapsed = Date.now() - startAt
  return Math.min(100, Math.round(elapsed / DURATION_MS * 100))
})

function onVideoError() {
  // MP4 不存在/加载失败 → 降级为 CSS 兜底动画，走计时器
  hasVideo.value = false
  startFallbackTimer()
}

function startFallbackTimer() {
  clearInterval(timer)
  timer = setInterval(() => {
    const left = Math.ceil((DURATION_MS - (Date.now() - startAt)) / 1000)
    countdown.value = Math.max(0, left)
    if (Date.now() - startAt >= DURATION_MS) finish()
  }, 200)
}

function finish() {
  if (finished) return
  finished = true
  clearInterval(timer)
  visible.value = false
  emit('done')
}

onMounted(async () => {
  // 探测 public/splash.mp4 是否存在
  try {
    const r = await fetch('/splash.mp4', { method: 'HEAD' })
    if (r.ok) {
      hasVideo.value = true
      // 视频自动播放（autoplay+muted 一般可直接播），ended 回调已在模板绑定
      // 兜底：12 秒强制结束，防止视频卡住
      timer = setInterval(() => {
        if (Date.now() - startAt > 12000) finish()
      }, 500)
      return
    }
  } catch (e) { /* 无视频 */ }
  startFallbackTimer()
})

onBeforeUnmount(() => clearInterval(timer))
</script>

<style scoped>
.splash-screen {
  position: fixed; inset: 0; z-index: 500;
  background: #0f172a; display: flex; flex-direction: column;
  align-items: center; justify-content: center; overflow: hidden;
}
.splash-video {
  position: absolute; inset: 0; width: 100%; height: 100%;
  object-fit: cover;
}
.splash-fallback {
  display: flex; flex-direction: column; align-items: center; gap: 10px;
  animation: fb-pop .6s ease both;
}
.fb-logo { font-size: 72px; animation: fb-float 2s ease-in-out infinite; }
.fb-title { font-size: 26px; font-weight: 800; letter-spacing: .5px; }
.fb-sub { font-size: 13px; color: #93a0c8; }
@keyframes fb-pop { from { opacity: 0; transform: scale(.92); } to { opacity: 1; transform: scale(1); } }
@keyframes fb-float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-8px); } }

.skip-btn {
  position: absolute; top: max(18px, env(safe-area-inset-top)); right: 18px;
  background: rgba(13, 19, 48, .7); border: 1px solid #2a3560; color: #e6ecff;
  padding: 8px 16px; border-radius: 999px; font-size: 13px; z-index: 2;
  backdrop-filter: blur(6px);
}
.skip-btn:active { background: rgba(45, 212, 191, .25); }
.skip-count { color: #2dd4bf; margin-left: 4px; font-weight: 700; }

.skip-bar {
  position: absolute; bottom: max(14px, env(safe-area-inset-bottom)); left: 0; right: 0;
  height: 3px; background: rgba(42, 53, 96, .4); z-index: 2;
}
.skip-bar-fill { height: 100%; background: #2dd4bf; transition: width .2s linear; }
</style>

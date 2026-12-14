<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'

const emit = defineEmits(['done'])
const still = new URLSearchParams(location.search).get('still') === '1'
const reducedMotion = ref(false)
const ready = ref(still)
const glyphs = [
  { text: '珠', fromX: '-80vw', fromY: '12vh', rotate: '-18deg' },
  { text: '事', fromX: '0', fromY: '-70vh', rotate: '12deg' },
  { text: '通', fromX: '80vw', fromY: '10vh', rotate: '18deg' },
]
const particles = [
  { x: '-68px', y: '-40px', size: '5px' },
  { x: '-50px', y: '-64px', size: '4px' },
  { x: '-25px', y: '-76px', size: '6px' },
  { x: '4px', y: '-82px', size: '4px' },
  { x: '34px', y: '-69px', size: '5px' },
  { x: '62px', y: '-48px', size: '4px' },
  { x: '75px', y: '-17px', size: '6px' },
  { x: '68px', y: '22px', size: '4px' },
  { x: '44px', y: '54px', size: '5px' },
  { x: '16px', y: '69px', size: '4px' },
  { x: '-18px', y: '64px', size: '6px' },
  { x: '-49px', y: '47px', size: '4px' },
  { x: '-72px', y: '18px', size: '5px' },
  { x: '-82px', y: '-12px', size: '4px' },
  { x: '-40px', y: '-8px', size: '3px' },
  { x: '40px', y: '2px', size: '3px' },
]
let timer

onMounted(() => {
  reducedMotion.value = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (reducedMotion.value) ready.value = true
  else if (!still) timer = window.setTimeout(() => { ready.value = true }, 5000)
})

onBeforeUnmount(() => window.clearTimeout(timer))
</script>

<template>
  <div
    class="splash"
    :class="{ still, 'reduced-motion': reducedMotion }"
    @click="emit('done')"
  >
    <div class="backdrop" aria-hidden="true"></div>

    <div class="mascot" aria-hidden="true">
      <i></i>
      <i></i>
    </div>
    <div class="particles" aria-hidden="true">
      <i
        v-for="(particle, index) in particles"
        :key="index"
        :style="{
          '--dx': particle.x,
          '--dy': particle.y,
          '--size': particle.size,
          '--delay': `${2.02 + (index % 4) * 0.025}s`,
        }"
      ></i>
    </div>

    <main class="content">
      <h1 class="brand" aria-label="珠事通">
        <span
          v-for="(glyph, index) in glyphs"
          :key="glyph.text"
          :style="{
            '--from-x': glyph.fromX,
            '--from-y': glyph.fromY,
            '--rotate': glyph.rotate,
            '--delay': `${2.9 + index * 0.1}s`,
          }"
        >{{ glyph.text }}</span>
      </h1>
      <p class="subtitle">珠科校园办事助手</p>
      <p class="slogan">带什么 · 去哪办 · 几点办 · 怎么走</p>
      <button
        class="start"
        :disabled="!ready"
        :aria-hidden="!ready"
        @click.stop="emit('done')"
      >开始使用</button>
    </main>

    <p class="foot">信息公开整理 · 最终以窗口答复为准</p>
  </div>
</template>

<style scoped>
.splash {
  position: absolute;
  inset: 0;
  z-index: 100;
  min-height: 100%;
  overflow: hidden;
  color: #fff;
  text-align: center;
  background: #102748;
  isolation: isolate;
}

.backdrop {
  position: absolute;
  inset: 0;
  z-index: -1;
  background-image:
    linear-gradient(180deg, rgba(8, 27, 57, .52) 0%, rgba(9, 25, 50, .58) 45%, rgba(5, 15, 31, .84) 100%),
    url('./assets/splash-campus.jpg');
  background-position: center;
  background-size: cover;
  transform: scale(1.02);
}

.mascot {
  position: absolute;
  top: 28%;
  left: 50%;
  display: flex;
  width: 84px;
  height: 64px;
  align-items: center;
  justify-content: center;
  gap: 12px;
  border-radius: 48% 52% 47% 47%;
  background: linear-gradient(145deg, #7db8ff, #396bdc);
  box-shadow: 0 12px 30px rgba(8, 24, 58, .36), inset 0 2px 6px rgba(255, 255, 255, .24);
  animation: mascot-sequence 2.62s cubic-bezier(.2, .75, .25, 1) both;
}

.mascot i {
  width: 9px;
  height: 18px;
  border-radius: 50%;
  background: #fff;
  box-shadow: 0 0 8px rgba(255, 255, 255, .35);
}

.particles {
  position: absolute;
  top: 28%;
  left: 50%;
  width: 0;
  height: 0;
}

.particles i {
  position: absolute;
  top: 0;
  left: 0;
  width: var(--size);
  height: var(--size);
  border-radius: 50%;
  background: #d7ecff;
  box-shadow: 0 0 8px rgba(190, 224, 255, .9);
  animation: particle-scatter .85s cubic-bezier(.15, .6, .25, 1) var(--delay) both;
}

.content {
  position: absolute;
  top: 41%;
  left: 50%;
  width: calc(100% - 32px);
  transform: translateX(-50%);
}

.brand {
  display: flex;
  justify-content: center;
  gap: .2em;
  margin: 0;
  padding-left: .2em;
  font-size: clamp(36px, 10.5vw, 46px);
  font-weight: 750;
  letter-spacing: .16em;
  line-height: 1.2;
  text-shadow: 0 2px 16px rgba(0, 0, 0, .24);
}

.brand span {
  display: inline-block;
  opacity: 0;
  animation: glyph-fly .62s cubic-bezier(.16, 1, .3, 1) var(--delay) both;
}

.subtitle,
.slogan,
.start,
.foot {
  opacity: 0;
  animation: fade-up .38s ease-out both;
}

.subtitle {
  margin: 12px 0 0;
  font-size: 15px;
  letter-spacing: .18em;
  animation-delay: 3.75s;
}

.slogan {
  margin: 12px 0 0;
  font-size: 13px;
  letter-spacing: .04em;
  animation-delay: 4.16s;
}

.start {
  min-width: 144px;
  min-height: 46px;
  margin-top: 40px;
  padding: 0 32px;
  border: 0;
  border-radius: 999px;
  color: #294d7d;
  background: #fff;
  box-shadow: 0 5px 18px rgba(0, 0, 0, .16);
  font-size: 15px;
  font-weight: 700;
  animation-delay: 4.56s;
}

.start:disabled {
  cursor: default;
}

.foot {
  position: absolute;
  right: 12px;
  bottom: max(42px, calc(env(safe-area-inset-bottom) + 24px));
  left: 12px;
  margin: 0;
  color: rgba(255, 255, 255, .84);
  font-size: 11px;
  letter-spacing: .04em;
  animation-delay: 4.6s;
}

@keyframes mascot-sequence {
  0% { transform: translate(-50%, 90vh) scale(.45); opacity: 0; }
  30% { transform: translate(-50%, 0) scale(1.06); opacity: 1; }
  35% { transform: translate(-50%, 0) scale(1); opacity: 1; }
  43% { transform: translate(-50%, -5px) scale(1); opacity: 1; }
  51% { transform: translate(-50%, 0) scale(1); opacity: 1; }
  59% { transform: translate(-50%, -5px) scale(1); opacity: 1; }
  67% { transform: translate(-50%, 0) scale(1); opacity: 1; }
  75% { transform: translate(-50%, -4px) scale(1); opacity: 1; }
  82% { transform: translate(-50%, 0) scale(1.2); opacity: 1; }
  100% { transform: translate(-50%, 0) scale(1.6); opacity: 0; }
}

@keyframes particle-scatter {
  0% { transform: translate(0, 0) scale(.2); opacity: 0; }
  15% { opacity: 1; }
  100% { transform: translate(var(--dx), var(--dy)) scale(.25); opacity: 0; }
}

@keyframes glyph-fly {
  from {
    transform: translate(var(--from-x), var(--from-y)) rotate(var(--rotate)) scale(.7);
    opacity: 0;
  }
  to { transform: translate(0, 0) rotate(0) scale(1); opacity: 1; }
}

@keyframes fade-up {
  from { transform: translateY(12px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

.still .mascot,
.still .particles,
.reduced-motion .mascot,
.reduced-motion .particles {
  display: none;
}

.still .brand span,
.still .subtitle,
.still .slogan,
.still .start,
.still .foot,
.reduced-motion .brand span,
.reduced-motion .subtitle,
.reduced-motion .slogan,
.reduced-motion .start,
.reduced-motion .foot {
  transform: none;
  opacity: 1;
  animation: none;
}

@media (prefers-reduced-motion: reduce) {
  .mascot,
  .particles {
    display: none;
  }

  .brand span,
  .subtitle,
  .slogan,
  .start,
  .foot {
    transform: none;
    opacity: 1;
    animation: none;
  }
}
</style>

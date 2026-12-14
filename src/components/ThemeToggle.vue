<script setup>
import { computed } from 'vue'
const props = defineProps({
  mode: { type: String, required: true },
  resolved: { type: String, required: true },
})
defineEmits(['cycle'])
const label = computed(() =>
  props.mode === 'auto'
    ? `Automatic · currently ${props.resolved}`
    : `${props.mode === 'dark' ? 'Dark' : 'Light'} mode`,
)
const next = computed(
  () => ({ light: 'dark', dark: 'automatic', auto: 'light' })[props.mode],
)
</script>

<template>
  <button
    class="theme-toggle"
    type="button"
    :data-mode="mode"
    :aria-label="`${label}. Switch to ${next} mode`"
    aria-describedby="theme-tooltip"
    @click="$emit('cycle')"
  >
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="1.5"
      stroke-linecap="round"
      stroke-linejoin="round"
      aria-hidden="true"
    >
      <g class="theme-symbol theme-sun">
        <circle cx="12" cy="12" r="4" />
        <path
          d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19M5 19l1.4-1.4M17.6 6.4 19 5"
        />
      </g>
      <g class="theme-symbol theme-moon">
        <path d="M20.5 14A8.5 8.5 0 0 1 10 3.5 8.5 8.5 0 1 0 20.5 14Z" />
      </g>
      <g class="theme-symbol theme-auto">
        <circle cx="8" cy="9" r="3" />
        <path d="M8 2v1M1 9h1m1-5 1 1m-1 9 1-1m9-9-1 1" />
        <path d="M21 15a6.5 6.5 0 0 1-8-8 6.5 6.5 0 1 0 8 8Z" />
      </g>
    </svg>
    <span id="theme-tooltip" role="tooltip" class="theme-tooltip">{{
      label
    }}</span>
  </button>
</template>

<style scoped>
.theme-toggle {
  position: relative;
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  padding: 8px;
  border: 0;
  background: transparent;
  color: var(--accent-ink);
  flex: 0 0 44px;
}
.theme-toggle svg {
  width: 26px;
  height: 26px;
  overflow: visible;
}
.theme-symbol {
  opacity: 0;
  transform: rotate(-35deg) scale(0.65);
  transform-origin: 12px 12px;
  transition:
    opacity 0.4s ease,
    transform 0.4s ease;
}
[data-mode='light'] .theme-sun,
[data-mode='dark'] .theme-moon,
[data-mode='auto'] .theme-auto {
  opacity: 1;
  transform: rotate(0) scale(1);
}
.theme-tooltip {
  position: absolute;
  top: calc(100% + 6px);
  right: 0;
  width: max-content;
  max-width: 210px;
  padding: 7px 10px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--surface);
  color: var(--ink);
  font-size: 11px;
  line-height: 1.4;
  opacity: 0;
  visibility: hidden;
  transform: translateY(-4px);
  transition:
    opacity 0.15s ease,
    transform 0.15s ease,
    visibility 0.15s;
  pointer-events: none;
  z-index: 5;
}
.theme-toggle:hover .theme-tooltip,
.theme-toggle:focus-visible .theme-tooltip {
  opacity: 1;
  visibility: visible;
  transform: translateY(0);
}
@media (prefers-reduced-motion: reduce) {
  .theme-symbol,
  .theme-tooltip {
    transition: none;
  }
}
</style>

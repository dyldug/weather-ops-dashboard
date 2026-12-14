<script setup>
import { computed } from 'vue'
const props = defineProps({
  code: { type: Number, default: 0 },
  night: Boolean,
})
const rainy = computed(() => props.code >= 51 && props.code <= 99)
const snowy = computed(
  () =>
    (props.code >= 71 && props.code <= 77) ||
    props.code === 85 ||
    props.code === 86,
)
const cloudy = computed(() => props.code > 0)
</script>
<template>
  <svg
    class="weather-glyph"
    viewBox="-12 -12 144 132"
    fill="none"
    aria-hidden="true"
  >
    <g :transform="cloudy ? 'translate(-12 -8)' : undefined">
      <g
        v-if="!night"
        class="sun-rays"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
      >
        <path
          d="M60 7v9m0 65v9M19 49h9m65 0h9M31 20l6 6m46 46 6 6M89 20l-6 6M37 72l-6 6"
        />
        <circle cx="60" cy="49" r="23" fill="currentColor" fill-opacity=".17" />
      </g>
      <path
        v-else
        d="M72 17a29 29 0 1 0 28 40 29 29 0 0 1-28-40Z"
        stroke="currentColor"
        stroke-width="2"
        fill="currentColor"
        fill-opacity=".15"
      />
    </g>
    <g transform="translate(10 10)">
      <path
        v-if="cloudy"
        class="cloud"
        d="M32 75a16 16 0 1 1 4-31 22 22 0 0 1 42-2 17 17 0 1 1 11 33Z"
        fill="var(--surface)"
        stroke="currentColor"
        stroke-width="2"
      />
      <g
        v-if="rainy"
        class="rain"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
      >
        <path v-if="snowy" d="M40 88v12m-6-6h12m25-6v12m-6-6h12" />
        <path v-else d="m43 87-4 10m22-10-4 10m22-10-4 10" />
      </g>
      <path
        v-if="code >= 95"
        d="m66 61-10 18h10l-7 17 22-25H69l9-10Z"
        fill="currentColor"
      />
    </g>
  </svg>
</template>

<script setup>
defineProps({ name: { type: String, required: true } })
</script>
<template>
  <svg
    class="guide-icon"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.5"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path
      v-if="name === 'clothes'"
      d="m8 4-5 3 3 5 2-1v9h8v-9l2 1 3-5-5-3c0 4-8 4-8 0Z"
    />
    <g v-else-if="name === 'umbrella'">
      <path
        d="M3 12a9 9 0 0 1 18 0c-2-2-4-2-6 0-2-2-4-2-6 0-2-2-4-2-6 0Zm9 0v7a2 2 0 0 0 4 0M12 2v1"
      />
    </g>
    <g v-else>
      <circle cx="12" cy="12" r="4" />
      <path
        d="M12 1v2m0 18v2M1 12h2m18 0h2M4.2 4.2l1.4 1.4m12.8 12.8 1.4 1.4m0-15.6-1.4 1.4M5.6 18.4l-1.4 1.4"
      />
    </g>
  </svg>
</template>

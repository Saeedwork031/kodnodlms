<script setup lang="ts">
defineProps<{ message: string; kind?: 'error' | 'success' | 'info' }>();
</script>
<template>
  <div
    v-if="message"
    :class="['notice', kind || 'info']"
    :role="kind === 'error' ? 'alert' : 'status'"
  >
    {{ message }}<slot />
  </div>
</template>

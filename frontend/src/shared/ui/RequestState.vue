<script setup lang="ts">
defineProps<{
  loading?: boolean;
  error?: string;
  empty?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
}>();
defineEmits<{ retry: [] }>();
</script>
<template>
  <div v-if="loading" role="status" class="request-state">
    <span class="spinner" />Loading your school records…
  </div>
  <div v-else-if="error" role="alert" class="request-state error-state">
    <strong>We couldn’t load this page</strong>
    <p>{{ error }}</p>
    <button class="button secondary" @click="$emit('retry')">Try again</button>
  </div>
  <div v-else-if="empty" class="request-state">
    <strong>{{ emptyTitle || 'Nothing here yet' }}</strong>
    <p>{{ emptyDescription }}</p>
    <slot name="action" />
  </div>
  <slot v-else />
</template>

<script setup lang="ts">
defineProps<{ title: string; description?: string; eyebrow?: string }>();
</script>
<template>
  <header class="page-heading">
    <div>
      <p v-if="eyebrow" class="eyebrow">{{ eyebrow }}</p>
      <h1>{{ title }}</h1>
      <p v-if="description" class="page-description">{{ description }}</p>
    </div>
    <div class="heading-actions"><slot /></div>
  </header>
</template>
<style scoped>
.heading-actions {
  display: flex;
  flex-wrap: wrap;
  flex-shrink: 1;
  max-width: 100%;
  min-width: 0;
  align-items: center;
  gap: 10px;
}
</style>

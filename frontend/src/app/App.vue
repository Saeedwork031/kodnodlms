<script setup lang="ts">
import { RouterView, useRoute, useRouter } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import AppShell from '@/app/layouts/AppShell.vue';
import { useAccessRefresh } from '@/shared/auth/useAccessRefresh';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
const session = useSession();
const route = useRoute();
const router = useRouter();
useAccessRefresh();
async function retry() {
  try {
    await session.bootstrap();
    await router.replace(window.location.pathname.replace(/^\/daymark/, '') || '/');
  } catch {
    /* Error remains visible until connection succeeds. */
  }
}
</script>
<template>
  <main v-if="session.bootstrapError" class="auth-page">
    <section class="auth-card">
      <h1>Your school is a moment away.</h1>
      <p role="alert">{{ session.bootstrapError }}</p>
      <button class="button primary" @click="retry">Try again</button>
    </section>
  </main>
  <AppShell
    v-else-if="
      session.state.authenticated &&
      session.campus &&
      !['/setup', '/accept', '/recover', '/no-access'].includes(route.path)
    "
    ><NoticeBanner :message="session.revalidationError" kind="error" /><RouterView
      :key="session.scope + route.path" /></AppShell
  ><RouterView
    v-else-if="route.meta.public || ['/setup', '/no-access', '/service'].includes(route.path)"
  />
  <p v-else role="status">Checking your school access…</p>
</template>

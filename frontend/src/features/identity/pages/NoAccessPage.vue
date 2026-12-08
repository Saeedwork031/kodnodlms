<script setup lang="ts">
import { useRouter } from 'vue-router';
import { useSession } from '@/shared/auth/session';
const session = useSession();
const router = useRouter();
async function signout() {
  if (await session.logout()) await router.push('/login');
}
async function refresh() {
  await session.bootstrap();
  if (session.campus) await router.push('/');
}
</script>
<template>
  <main class="auth-page">
    <section class="auth-card">
      <h1>Your school access is not ready yet.</h1>
      <p>
        Accept your school’s invitation or ask the owner to review your campus access. Your account
        does not currently have an active campus.
      </p>
      <div class="footer-actions">
        <button class="button primary" @click="refresh">Check again</button
        ><button class="button secondary" @click="signout">Sign out</button>
      </div>
    </section>
  </main>
</template>

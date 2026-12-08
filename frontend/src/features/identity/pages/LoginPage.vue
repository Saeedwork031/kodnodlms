<script setup lang="ts">
import { ref } from 'vue';
import { useRouter, RouterLink } from 'vue-router';
import { CheckCheck, ArrowRight } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
const session = useSession();
const router = useRouter();
const user = ref('');
const password = ref('');
const saving = ref(false);
const error = ref('');
async function submit() {
  saving.value = true;
  error.value = '';
  try {
    await session.login(user.value, password.value);
    await router.replace(session.campus ? '/' : '/setup');
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not sign in.';
  } finally {
    saving.value = false;
  }
}
</script>
<template>
  <main class="auth-layout">
    <div class="auth-story">
      <a class="wordmark" href="/daymark/"
        ><span class="brand-icon"><CheckCheck :size="23" /></span>daymark.</a
      >
      <div>
        <p class="eyebrow">A LITTLE CLARITY, EVERY DAY</p>
        <h1>More time for<br />what matters.</h1>
        <p>
          Your people, your classrooms, your whole school.<br />All together in one thoughtful
          workspace.
        </p>
        <div class="story-lines"><span /><span /><span /><span /></div>
      </div>
      <small>One school day at a time.</small>
    </div>
    <section class="auth-form">
      <div>
        <p class="eyebrow">WELCOME BACK</p>
        <h1>Good to see you.</h1>
        <p class="page-description">Sign in to your school workspace.</p>
        <NoticeBanner :message="error" kind="error" />
        <form @submit.prevent="submit">
          <label
            >Email or username<input
              v-model="user"
              name="username"
              autocomplete="username"
              required
              autofocus
              placeholder="you@school.edu" /></label
          ><label
            >Password<input
              v-model="password"
              type="password"
              name="password"
              autocomplete="current-password"
              required
              placeholder="Your password" /></label
          ><button class="button primary full" :disabled="saving">
            {{ saving ? 'Signing in…' : 'Sign in' }}<ArrowRight :size="17" />
          </button>
        </form>
        <RouterLink class="text-link next-action" to="/recover">Need help signing in?</RouterLink>
        <p class="form-help">Use the account provided by your school administrator.</p>
      </div>
    </section>
  </main>
</template>

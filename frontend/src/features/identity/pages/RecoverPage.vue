<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { RouterLink, useRoute, useRouter } from 'vue-router';
import { command } from '@/shared/api/client';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
const route = useRoute();
const router = useRouter();
const token = computed(() => route.hash.slice(1));
const password = ref('');
const confirm = ref('');
const busy = ref(false);
const done = ref(false);
const error = ref('');
watch(
  () => route.hash,
  (value) => {
    if (value) {
      done.value = false;
      error.value = '';
      password.value = '';
      confirm.value = '';
    }
  },
);
async function recover() {
  error.value = '';
  if (password.value !== confirm.value) {
    error.value = 'The two passwords must match.';
    return;
  }
  busy.value = true;
  try {
    await command('identity.recover', { token: token.value, password: password.value });
    password.value = '';
    confirm.value = '';
    done.value = true;
    await router.replace('/recover');
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Recovery was not confirmed.';
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <main class="auth-page">
    <section class="auth-card">
      <RouterLink class="wordmark" to="/login">daymark.</RouterLink>
      <h1>{{ done ? 'Your password is updated.' : 'Recover your school account.' }}</h1>
      <NoticeBanner :message="error" kind="error" /><template v-if="done"
        ><p>Previous sessions have been revoked. Sign in with your new password.</p>
        <RouterLink class="button primary" to="/login">Continue to sign in</RouterLink></template
      >
      <form v-else-if="token" @submit.prevent="recover">
        <p>This private link expires after one hour and can be used once.</p>
        <label
          >New password<input
            v-model="password"
            type="password"
            autocomplete="new-password"
            minlength="12"
            maxlength="72"
            required /></label
        ><label
          >Confirm new password<input
            v-model="confirm"
            type="password"
            autocomplete="new-password"
            minlength="12"
            maxlength="72"
            required /></label
        ><button class="button primary" :disabled="busy">
          {{ busy ? 'Updating…' : 'Set new password' }}
        </button>
      </form>
      <template v-else
        ><p>
          Contact your school owner to verify your identity and receive a private recovery link.
          Owners use the platform operator's recovery procedure.
        </p>
        <RouterLink class="text-link" to="/login">Return to sign in</RouterLink></template
      >
    </section>
  </main>
</template>

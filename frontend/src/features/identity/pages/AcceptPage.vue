<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useRoute, RouterLink } from 'vue-router';
import { command, rpc } from '@/shared/api/client';
import { useSession } from '@/shared/auth/session';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
const route = useRoute();
const session = useSession();
const token = route.hash.slice(1);
const info = ref<{
  school_name: string;
  campus_name: string;
  role: string;
  needs_password: boolean;
  signed_in_as_invitee: boolean;
}>();
const password = ref('');
const busy = ref(false);
const error = ref('');
const accepted = ref(false);
async function load() {
  busy.value = true;
  try {
    info.value = await rpc('daymark.api.v1.identity.invitation_info', { token }, { post: true });
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Invitation is unavailable.';
  } finally {
    busy.value = false;
  }
}
async function accept() {
  busy.value = true;
  error.value = '';
  try {
    await command('identity.accept', {
      token,
      password: info.value?.needs_password ? password.value : null,
    });
    password.value = '';
    accepted.value = true;
    window.history.replaceState(null, '', window.location.pathname);
    await session.bootstrap();
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not accept invitation.';
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>
<template>
  <main class="auth-page">
    <section class="auth-card">
      <RouterLink class="wordmark" to="/">daymark.</RouterLink>
      <h1>{{ accepted ? 'You’re part of the school.' : 'A warm welcome awaits.' }}</h1>
      <NoticeBanner :message="error" kind="error" />
      <p v-if="busy && !info">Checking your invitation…</p>
      <template v-else-if="accepted"
        ><p>Your campus access is ready. Sign in with your own account to continue.</p>
        <RouterLink class="button primary" to="/login">Continue to sign in</RouterLink></template
      >
      <form v-else-if="info" @submit.prevent="accept">
        <p>You’re invited to {{ info.school_name }} · {{ info.campus_name }} as {{ info.role }}.</p>
        <label v-if="info.needs_password"
          >Choose your password<input
            v-model="password"
            type="password"
            autocomplete="new-password"
            required
            minlength="12"
            maxlength="72"
          /><small>At least 12 characters. Use a unique passphrase.</small></label
        >
        <p v-else-if="!info.signed_in_as_invitee">
          Sign in to the account that received this invitation, then reopen this private link.
        </p>
        <button
          class="button primary"
          :disabled="busy || (!info.needs_password && !info.signed_in_as_invitee)"
        >
          {{ busy ? 'Joining…' : 'Accept invitation' }}</button
        ><RouterLink
          v-if="!info.needs_password && !info.signed_in_as_invitee"
          class="text-link next-action"
          to="/login"
          >Sign in</RouterLink
        >
      </form>
    </section>
  </main>
</template>

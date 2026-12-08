<script setup lang="ts">
import { computed, reactive, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { command, newKey, rpc } from '@/shared/api/client';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
const props = defineProps<{
  members: { user: string; full_name: string; active: number; school_role: string }[];
}>();
const session = useSession();
const eligible = computed(() =>
  props.members.filter(
    (m, index, all) =>
      m.active &&
      m.user !== session.state.user &&
      m.school_role !== 'Owner' &&
      all.findIndex((p) => p.user === m.user) === index,
  ),
);
const form = reactive({ user: '', verification_reason: '', idempotency_key: newKey() });
const busy = ref(false);
const error = ref('');
const link = ref('');
async function issue() {
  busy.value = true;
  error.value = '';
  link.value = '';
  try {
    const result = await command<{ recovery: string }>('identity.issue_recovery', {
      ...form,
      campus: session.selected,
    });
    const value = await rpc<{ path: string }>(
      'daymark.api.v1.identity.recovery_link',
      { campus: session.selected, name: result.recovery },
      { post: true },
    );
    link.value = new URL(value.path, window.location.origin).href;
    form.idempotency_key = newKey();
    form.verification_reason = '';
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Recovery could not be prepared.';
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <details class="section-panel">
    <summary>Verified account recovery</summary>
    <p class="form-help">
      Verify the person's identity using your school records before creating a link. You must own
      every active campus on their account. Privileged and owner accounts use trusted operator
      recovery.
    </p>
    <form class="inline-form" @submit.prevent="issue">
      <NoticeBanner :message="error" kind="error" /><label
        >School member to recover<select v-model="form.user" required>
          <option value="" disabled>Choose member</option>
          <option v-for="m in eligible" :key="m.user" :value="m.user">
            {{ m.full_name }} · {{ m.user }}
          </option>
        </select></label
      ><label
        >Identity verification record<textarea
          v-model="form.verification_reason"
          required
          minlength="20"
          maxlength="500"
          placeholder="Describe how identity was verified; do not copy private ID numbers."
        /></label
      ><button class="button secondary" :disabled="busy">Create private recovery link</button>
    </form>
    <template v-if="link"
      ><label
        >Recovery link<input
          :value="link"
          readonly
          @focus="($event.target as HTMLInputElement).select()"
      /></label>
      <p class="form-help">
        Valid once for one hour. Share only through the verified handoff. No email has been sent.
        Creating a new recovery revokes earlier unused links.
      </p>
      <button class="text-link" @click="link = ''">Hide recovery link</button></template
    >
  </details>
</template>

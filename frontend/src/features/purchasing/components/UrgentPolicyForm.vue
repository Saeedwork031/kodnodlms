<script setup lang="ts">
import { reactive } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import { schoolToday, money } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { UrgentPolicy } from '../types';
const props = defineProps<{ policy: UrgentPolicy }>();
const emit = defineEmits<{ saved: [] }>();
const session = useSession();
const command = useCommand();
const form = reactive({
  effective_from: schoolToday(),
  urgent_enabled: Boolean(props.policy.current?.urgent_enabled),
  urgent_limit: String(props.policy.current?.urgent_limit || 0),
  reason: '',
});
async function save() {
  if (
    await command.send('purchasing.urgent_policy', {
      ...form,
      campus: session.selected,
      expected_version: props.policy.latest_version,
    })
  ) {
    form.reason = '';
    emit('saved');
  }
}
</script>
<template>
  <details class="section-panel">
    <summary>
      Urgent purchasing policy ·
      {{
        policy.current?.urgent_enabled
          ? `Limit ${money(policy.current.urgent_limit)}`
          : 'Disabled / unconfigured'
      }}
    </summary>
    <p class="form-help">
      Urgent requests receive priority in the approval list. They still need another owner or
      principal to approve before an order or stock receipt.
    </p>
    <form v-if="session.campus?.roles.includes('Owner')" class="inline-form" @submit.prevent="save">
      <NoticeBanner :message="command.error.value" kind="error" /><label class="checkbox-label"
        ><input v-model="form.urgent_enabled" type="checkbox" />Enable urgent purchasing
        review</label
      >
      <div class="form-grid">
        <label
          >Effective from<input
            v-model="form.effective_from"
            type="date"
            :min="schoolToday()"
            required /></label
        ><label
          >Maximum urgent request (PKR)<input
            v-model="form.urgent_limit"
            type="number"
            min="0"
            step="0.01"
            required
        /></label>
      </div>
      <label>Policy approval reason<textarea v-model="form.reason" required minlength="15" /></label
      ><button class="button secondary" :disabled="command.busy.value">
        Approve urgent policy
      </button>
    </form>
    <ul>
      <li v-for="p in policy.history" :key="p.name">
        Version {{ p.version }} · {{ p.effective_from }} ·
        {{ p.urgent_enabled ? money(p.urgent_limit) : 'Disabled' }} · {{ p.reason }}
      </li>
    </ul>
  </details>
</template>

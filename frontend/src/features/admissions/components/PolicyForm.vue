<script setup lang="ts">
import { ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import { schoolToday } from '@/shared/formatters';
import type { AdmissionsWorkspace } from '../types';
const props = defineProps<{ version: number; policy?: AdmissionsWorkspace['policy'] }>(),
  emit = defineEmits<{ saved: []; cancel: [] }>();
const session = useSession(),
  command = useCommand(),
  effective = ref(schoolToday()),
  mode = ref(props.policy?.fee_plan_mode || 'Manual review'),
  reason = ref('');
async function save() {
  if (
    await command.send('admissions.configure', {
      campus: session.selected,
      effective_from: effective.value,
      expected_version: props.version,
      fee_plan_mode: mode.value,
      required_documents: [],
      reason: reason.value,
    })
  )
    emit('saved');
}
</script>
<template>
  <form class="section-panel commerce-form homework-form" @submit.prevent="save">
    <h2>Admission settings</h2>
    <NoticeBanner :message="command.error.value" kind="error" />
    <p v-if="policy" class="form-help">
      Current fee-plan setting: {{ policy.fee_plan_mode }} · Effective from
      {{ policy.effective_from }}.
    </p>
    <p class="form-help">
      Documents are optional for every admission, including pending applications. These settings
      control fee-plan assignment from the selected effective date. Existing-student imports receive
      no new admission charges.
    </p>
    <div class="form-grid two">
      <label>Effective from<input v-model="effective" type="date" required /></label
      ><label
        >Fee-plan assignment<select v-model="mode">
          <option>Manual review</option>
          <option>Automatic class policy</option>
        </select></label
      >
    </div>
    <label
      >Reason for this change<input v-model="reason" minlength="10" maxlength="500" required
    /></label>
    <div class="form-actions">
      <button class="button primary" :disabled="command.busy.value">Save admission settings</button
      ><button type="button" class="button quiet" @click="emit('cancel')">Cancel</button>
    </div>
  </form>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue';
import { useRouter } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { PayrollWorkspace } from '../types';
defineProps<{ workspace: PayrollWorkspace }>();
const session = useSession(),
  router = useRouter(),
  command = useCommand();
const input = useResource<{
  period: string;
  employees: { employee: string; employee_name: string }[];
}>();
const period = ref(''),
  reason = ref('');
const taxes = reactive<Record<string, { amount: string; reason: string }>>({});
async function load() {
  const value = await input.load('payroll.preparation', {
    campus: session.selected,
    period: period.value,
  });
  if (value) for (const e of value.employees) taxes[e.employee] = { amount: '', reason: '' };
}
async function prepare(manualTax: boolean) {
  const value = await command.send<{ run: string }>('payroll.prepare', {
    campus: session.selected,
    period: input.data.value?.period,
    reason: reason.value,
    withholding: manualTax
      ? input.data.value?.employees.map((e) => ({ employee: e.employee, ...taxes[e.employee] }))
      : [],
  });
  if (value) await router.push('/payroll/' + value.run);
}
</script>
<template>
  <section class="section-panel commerce-form homework-form">
    <h2>Prepare the monthly review</h2>
    <NoticeBanner :message="command.error.value" kind="error" />
    <form class="form-actions" @submit.prevent="load">
      <label
        >Payroll month<select v-model="period" required>
          <option value="">Choose a finalized month</option>
          <option
            v-for="p in workspace.periods.filter((p) => p.state === 'Finalized')"
            :key="p.period"
          >
            {{ p.period }}
          </option>
        </select></label
      ><button class="button secondary" :disabled="input.loading.value">Load approved staff</button>
    </form>
    <RequestState :loading="input.loading.value" :error="input.error.value" @retry="load">
      <form
        v-if="input.data.value"
        class="homework-form"
        @submit.prevent="prepare(workspace.settings?.tax_mode === 'Reviewed withholding')"
      >
        <p>
          {{ input.data.value.employees.length }} employees · {{ input.data.value.period }} ·
          {{ workspace.settings?.tax_mode }}
        </p>
        <div v-if="workspace.settings?.tax_mode === 'Reviewed withholding'" class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Employee</th>
                <th>Withholding (PKR)</th>
                <th>Review reference</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="e in input.data.value.employees" :key="e.employee">
                <td>{{ e.employee_name }}</td>
                <td>
                  <input
                    v-if="taxes[e.employee]"
                    v-model="taxes[e.employee]!.amount"
                    type="number"
                    min="0"
                    step="0.01"
                    required
                    :aria-label="'Withholding for ' + e.employee_name"
                  />
                </td>
                <td>
                  <input
                    v-if="taxes[e.employee]"
                    v-model="taxes[e.employee]!.reason"
                    minlength="5"
                    required
                    :aria-label="'Withholding review for ' + e.employee_name"
                  />
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <label
          >Preparation reason<textarea v-model="reason" minlength="5" maxlength="500" required />
        </label>
        <button
          class="button primary"
          :disabled="command.busy.value || period !== input.data.value.period"
        >
          Prepare payroll preview
        </button>
        <p class="form-help">
          The preview includes approved contracts, staff attendance, leave, advances and deductions.
          A separate owner or principal reviews it before posting.
        </p>
      </form>
    </RequestState>
  </section>
</template>

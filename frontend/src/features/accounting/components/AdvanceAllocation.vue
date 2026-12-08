<script setup lang="ts">
import RecordSelect from '@/shared/ui/RecordSelect.vue';
import { ref, watch } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { money } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { AccountingWorkspace, Balances } from '../types';
defineProps<{ workspace: AccountingWorkspace }>();
const session = useSession(),
  data = useResource<Balances>(),
  command = useCommand();
const student = ref(''),
  receipt = ref(''),
  invoice = ref(''),
  amount = ref(''),
  reason = ref(''),
  success = ref('');
async function load() {
  if (student.value)
    await data.load('accounting.balances', { campus: session.selected, student: student.value });
}
watch(student, () => {
  receipt.value = '';
  invoice.value = '';
  success.value = '';
  void load();
});
async function allocate() {
  const result = await command.send<{ outstanding: string; unallocated: string }>(
    'accounting.allocate',
    {
      campus: session.selected,
      student: student.value,
      receipt: receipt.value,
      invoice: invoice.value,
      amount: amount.value,
      reason: reason.value,
    },
  );
  if (result) {
    session.dirty = false;
    success.value = `Allocation saved · ${money(result.outstanding)} invoice due · ${money(
      result.unallocated,
    )} advance remaining`;
    await load();
  }
}
</script>
<template>
  <form
    class="section-panel commerce-form homework-form"
    @submit.prevent="allocate"
    @input="session.dirty = true"
  >
    <h2>Apply a student advance</h2>
    <p class="form-help">
      This allocates an earlier receipt. It does not create a new cash collection.
    </p>
    <NoticeBanner :message="command.error.value || data.error.value" kind="error" /><NoticeBanner
      :message="success"
      kind="success"
    />
    <RecordSelect v-model="student" label="Student" kind="Student" purpose="accounting" />
    <template v-if="data.data.value && !data.loading.value"
      ><label
        >Advance receipt<select v-model="receipt" required>
          <option value="">Choose receipt</option>
          <option v-for="row in data.data.value.advances" :key="row.name" :value="row.name">
            {{ row.name }} · {{ money(row.unallocated_amount) }}
          </option>
        </select></label
      ><label
        >Unpaid invoice<select v-model="invoice" required>
          <option value="">Choose invoice</option>
          <option
            v-for="row in data.data.value.invoices.filter((i) => !i.is_return)"
            :key="row.name"
            :value="row.name"
          >
            {{ row.name }} · {{ money(row.outstanding_amount) }}
          </option>
        </select></label
      ><label
        >Amount to apply · PKR<input
          v-model="amount"
          type="number"
          min="0.01"
          step="0.01"
          required /></label
      ><label
        >Allocation reason<input v-model="reason" minlength="5" maxlength="500" required /></label
      ><button class="button primary" :disabled="command.busy.value">
        Apply advance
      </button></template
    >
  </form>
</template>

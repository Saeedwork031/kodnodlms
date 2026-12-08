<script setup lang="ts">
import RecordSelect from '@/shared/ui/RecordSelect.vue';
import { computed, reactive, ref, watch } from 'vue';
import { useSession } from '@/shared/auth/session';
import { command, newKey } from '@/shared/api/client';
import { schoolToday, money } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { FeeStudent, Invoice } from '../types';
const props = defineProps<{
  students: FeeStudent[];
  invoices: Invoice[];
  initialInvoice?: Invoice;
}>();
const emit = defineEmits<{ saved: [message: string]; close: [] }>();
const session = useSession();
const error = ref('');
const busy = ref(false);
const today = schoolToday(session.campus?.timezone);
const form = reactive({
  student: props.initialInvoice?.custom_daymark_student || '',
  invoice: props.initialInvoice?.name || '',
  amount: '',
  posting_date: today,
  method: 'Cash',
  reference: '',
  idempotency_key: newKey(),
});
const choices = computed(() =>
  props.invoices.filter(
    (i) =>
      i.custom_daymark_student === form.student &&
      i.docstatus === 1 &&
      i.outstanding_amount > 0 &&
      !i.is_return,
  ),
);
const selected = computed(() => choices.value.find((i) => i.name === form.invoice));
watch(
  () => form.student,
  () => {
    form.invoice = '';
    form.amount = '';
  },
);
async function save() {
  busy.value = true;
  error.value = '';
  try {
    const result = await command<{
      receipt: string;
      outstanding: string | null;
      amount: string;
      unallocated: string;
    }>('fees.payment', { ...form, invoice: form.invoice || null, campus: session.selected });
    emit(
      'saved',
      `${result.receipt} saved · ${money(result.amount)} received${
        result.outstanding !== null
          ? ` · ${money(result.outstanding)} still due`
          : ` · ${money(result.unallocated)} in advance`
      }`,
    );
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'The payment was not confirmed.';
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <form class="inline-form" @submit.prevent="save">
    <div class="form-title">
      <div>
        <p class="eyebrow">A CLEAR RECORD, EVERY TIME</p>
        <h2>Collect a fee payment</h2>
      </div>
      <button type="button" class="text-link" :disabled="busy" @click="emit('close')">Close</button>
    </div>
    <NoticeBanner :message="error" kind="error" /><RecordSelect
      v-model="form.student"
      label="Student"
      kind="Student"
      purpose="fees"
    /><RecordSelect
      v-if="form.student"
      :key="form.student"
      v-model="form.invoice"
      label="Apply payment to"
      kind="Invoice"
      purpose="fees"
      :student="form.student"
      :required="false"
      empty-label="Advance payment for this student"
    />
    <div v-if="selected" class="balance-strip">
      <span
        >Invoice total<strong>{{ money(selected.grand_total) }}</strong></span
      ><span
        >Still to pay<strong>{{ money(selected.outstanding_amount) }}</strong></span
      >
    </div>
    <div class="form-grid">
      <label
        >Amount received (PKR)<input
          v-model="form.amount"
          type="number"
          min="0.01"
          step="0.01"
          :max="selected?.outstanding_amount"
          required
          placeholder="3,000" /></label
      ><label
        >Received on<input v-model="form.posting_date" type="date" :max="today" required
      /></label>
    </div>
    <div class="form-grid">
      <label
        >Payment method<select v-model="form.method">
          <option>Cash</option>
          <option>Bank</option>
        </select></label
      ><label
        >Transaction reference<input
          v-model="form.reference"
          :required="form.method === 'Bank'"
          maxlength="100"
          :placeholder="
            form.method === 'Bank' ? 'Bank transaction reference' : 'Optional receipt note'
          "
      /></label>
    </div>
    <p class="form-help">
      Record money already received by the school. A receipt appears only after the server confirms
      posting.
    </p>
    <button class="button primary" :disabled="busy">
      {{ busy ? 'Recording payment…' : 'Record payment' }}
    </button>
  </form>
</template>

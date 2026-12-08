<script setup lang="ts">
import RecordSelect from '@/shared/ui/RecordSelect.vue';
import { reactive, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { command, newKey } from '@/shared/api/client';
import { schoolToday } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { FeeStudent, Invoice } from '../types';
defineProps<{ students: FeeStudent[] }>();
const emit = defineEmits<{ saved: [message: string]; close: [] }>();
const session = useSession();
const error = ref('');
const busy = ref(false);
const today = schoolToday(session.campus?.timezone);
const form = reactive({
  student: '',
  label: 'Tuition fee',
  amount: '',
  posting_date: today,
  due_date: today,
  charge_reference: '',
  idempotency_key: newKey(),
});
async function save() {
  busy.value = true;
  error.value = '';
  try {
    const result = await command<Invoice>('fees.invoice', { ...form, campus: session.selected });
    emit('saved', `${result.name} posted. The student’s balance has been updated.`);
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'The invoice was not confirmed.';
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <form class="inline-form" @submit.prevent="save">
    <div class="form-title">
      <div>
        <p class="eyebrow">ONE-TIME CHARGE</p>
        <h2>Create a student fee</h2>
      </div>
      <button type="button" class="text-link" :disabled="busy" @click="emit('close')">Close</button>
    </div>
    <NoticeBanner :message="error" kind="error" /><RecordSelect
      v-model="form.student"
      label="Student"
      kind="Student"
      purpose="fees"
    />
    <div class="form-grid">
      <label>Charge label<input v-model="form.label" required maxlength="100" /></label
      ><label
        >Amount (PKR)<input
          v-model="form.amount"
          type="number"
          min="0.01"
          step="0.01"
          required
          placeholder="5,000"
      /></label>
    </div>
    <div class="form-grid">
      <label
        >Invoice date<input v-model="form.posting_date" type="date" :max="today" required /></label
      ><label
        >Due date<input v-model="form.due_date" type="date" :min="form.posting_date" required
      /></label>
    </div>
    <label
      >Unique charge reference<input
        v-model="form.charge_reference"
        required
        minlength="3"
        maxlength="100"
        placeholder="e.g. tuition-december-2026"
    /></label>
    <p class="form-help">
      Posting adds the charge to the student’s account. The same reference cannot be billed twice.
    </p>
    <button class="button primary" :disabled="busy">
      {{ busy ? 'Posting fee…' : 'Post fee' }}
    </button>
  </form>
</template>

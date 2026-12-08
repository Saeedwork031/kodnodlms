<script setup lang="ts">
import { reactive } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
const emit = defineEmits<{ saved: [] }>();
const session = useSession(),
  command = useCommand();
const form = reactive({
  title: '',
  effective_from: '',
  daily_hours: '',
  leave_year_start_month: '',
  annual_paid_days: '',
  proration: '',
  deposit_percent: '',
  deposit_cap: '',
});
async function save() {
  if (
    await command.send('employees.configure', {
      campus: session.selected,
      ...form,
      leave_year_start_month: Number(form.leave_year_start_month),
    })
  ) {
    session.dirty = false;
    emit('saved');
  }
}
</script>
<template>
  <form class="homework-form" @submit.prevent="save" @input="session.dirty = true">
    <NoticeBanner :message="command.error.value" kind="error" />
    <div class="form-grid">
      <label>Policy title<input v-model="form.title" required minlength="3" /></label
      ><label>Effective from<input v-model="form.effective_from" type="date" required /></label>
    </div>
    <div class="form-grid">
      <label
        >Working hours per day<input
          v-model="form.daily_hours"
          type="number"
          step="0.25"
          min="1"
          max="12"
          required /></label
      ><label
        >Annual paid leave days<input
          v-model="form.annual_paid_days"
          type="number"
          step="0.5"
          min="0"
          max="60"
          required
      /></label>
    </div>
    <div class="form-grid">
      <label
        >Leave year<select v-model="form.leave_year_start_month" required>
          <option value="">Choose approved boundary</option>
          <option value="1">January–December</option>
          <option value="3">March–February</option>
        </select></label
      ><label
        >Payroll proration<select v-model="form.proration" required>
          <option value="">Choose approved rule</option>
          <option>Working Days</option>
          <option>Calendar Days</option>
        </select></label
      >
    </div>
    <div class="form-grid">
      <label
        >Deposit deduction percentage<input
          v-model="form.deposit_percent"
          type="number"
          step="0.01"
          min="0"
          max="100"
          required /></label
      ><label
        >Deposit cap · PKR<input
          v-model="form.deposit_cap"
          type="number"
          step="0.01"
          min="0"
          required
      /></label>
    </div>
    <p class="form-help">
      Approving creates a permanent policy version. The campus working calendar supplies holidays.
      Existing finalized months retain their policy.
    </p>
    <button class="button primary" :disabled="command.busy.value">Approve staff policy</button>
  </form>
</template>

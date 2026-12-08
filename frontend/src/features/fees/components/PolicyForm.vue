<script setup lang="ts">
import { reactive } from 'vue';
import { schoolToday } from '@/shared/formatters';
import type { Policies, FeePolicy } from '../types';
defineProps<{ options: Policies; busy: boolean }>();
const emit = defineEmits<{ save: [value: Record<string, unknown>] }>();
const line = () => ({
  label: '',
  amount: '',
  frequency: 'Monthly',
  months: Array.from({ length: 12 }, (_, n) => n + 1),
  discountable: false,
  category: 'Fee',
  waivable: false,
});
const form = reactive({
  school_class: '',
  title: '',
  effective_from: schoolToday().slice(0, 7) + '-01',
  billing_calendar: 'Unconfigured',
  invoice_day: 1,
  due_day: 10,
  due_month_offset: 0,
  proration: 'Unconfigured',
  manual_discount_limit: 0,
  sibling_discount: 0,
  staff_discount: 0,
  security_treatment: 'Unconfigured',
  security_waiver: 'Unconfigured',
  supersedes: '',
  expected_version: 0,
  reason: '',
  lines: [line()],
});
function choose(old?: FeePolicy) {
  if (!old) {
    form.supersedes = '';
    return;
  }
  const year = Number(schoolToday().slice(0, 4));
  const month = Number(schoolToday().slice(5, 7));
  Object.assign(form, {
    school_class: old.school_class,
    title: old.title,
    effective_from: `${month === 12 ? year + 1 : year}-${String(
      month === 12 ? 1 : month + 1,
    ).padStart(2, '0')}-01`,
    billing_calendar: old.billing_calendar,
    invoice_day: old.invoice_day,
    due_day: old.due_day,
    due_month_offset: old.due_month_offset,
    proration: old.proration,
    manual_discount_limit: old.manual_discount_limit,
    sibling_discount: old.sibling_discount,
    staff_discount: old.staff_discount,
    security_treatment: old.security_treatment,
    security_waiver: old.security_waiver,
    supersedes: old.name,
    expected_version: old.version,
  });
  form.lines = old.lines.map((r) => ({
    ...line(),
    label: r.label,
    amount: String(r.amount),
    frequency: r.frequency,
    months: r.billable_months.split(',').map(Number),
    discountable: Boolean(r.discountable),
    category: r.category || 'Fee',
    waivable: Boolean(r.waivable),
  }));
}
function submit() {
  emit('save', {
    ...form,
    supersedes: form.supersedes || null,
    expected_version: form.supersedes ? form.expected_version : null,
  });
}
</script>
<template>
  <form class="inline-form" @submit.prevent="submit">
    <h2>Approve class fee rules</h2>
    <label
      >Replace a prior policy<select
        :value="form.supersedes"
        @change="
          choose(
            options.policies.find((p) => p.name === ($event.target as HTMLSelectElement).value),
          )
        "
      >
        <option value="">New non-overlapping policy</option>
        <option v-for="p in options.policies" :key="p.name" :value="p.name">
          {{ p.title }} · version {{ p.version }} · {{ p.effective_from }}
        </option>
      </select></label
    >
    <div class="form-grid">
      <label>Policy name<input v-model="form.title" required minlength="2" /></label
      ><label
        >Class<select v-model="form.school_class" required>
          <option value="" disabled>Choose class</option>
          <option v-for="c in options.classes" :key="c.name" :value="c.name">
            {{ c.class_name }}
          </option>
        </select></label
      ><label>Effective from<input v-model="form.effective_from" required type="date" /></label
      ><label
        >Billing calendar<select v-model="form.billing_calendar">
          <option>Unconfigured</option>
          <option>Monthly</option>
        </select></label
      >
    </div>
    <div class="form-grid three">
      <label
        >Invoice day<input
          v-model.number="form.invoice_day"
          required
          type="number"
          min="1"
          max="31" /></label
      ><label
        >Due day<input
          v-model.number="form.due_day"
          required
          type="number"
          min="1"
          max="31" /></label
      ><label
        >Due month<select v-model.number="form.due_month_offset">
          <option :value="0">Same month</option>
          <option :value="1">Next month</option>
        </select></label
      >
    </div>
    <p class="form-help">
      Days 29–31 use the last available day in a short month. Future replacement starts on a month
      boundary and preserves posted history.
    </p>
    <div class="form-grid">
      <label
        >Partial-month rule<select v-model="form.proration">
          <option>Unconfigured</option>
          <option>Full Month</option>
          <option>Calendar Days</option>
        </select></label
      ><label
        >Maximum manual discount (%)<input
          v-model.number="form.manual_discount_limit"
          type="number"
          min="0"
          max="100"
          step="0.01"
          required /></label
      ><label
        >Sibling discount (%)<input
          v-model.number="form.sibling_discount"
          type="number"
          min="0"
          max="100"
          step="0.01"
          required /></label
      ><label
        >Staff-child discount (%)<input
          v-model.number="form.staff_discount"
          type="number"
          min="0"
          max="100"
          step="0.01"
          required /></label
      ><label
        >Security accounting<select v-model="form.security_treatment">
          <option>Unconfigured</option>
          <option>Fee Income</option>
          <option>Refundable Deposit</option>
        </select></label
      ><label
        >Security concession rule<select v-model="form.security_waiver">
          <option>Unconfigured</option>
          <option>Allowed</option>
          <option>Forbidden</option>
        </select></label
      >
    </div>
    <fieldset v-for="(row, index) in form.lines" :key="index" class="policy-line">
      <legend>Charge {{ index + 1 }}</legend>
      <div class="form-grid">
        <label>Charge name<input v-model="row.label" required minlength="2" /></label
        ><label
          >Amount (PKR)<input
            v-model="row.amount"
            required
            type="number"
            min="0.01"
            step="0.01" /></label
        ><label
          >Frequency<select v-model="row.frequency">
            <option>Monthly</option>
            <option>Annual</option>
            <option>Admission</option>
          </select></label
        ><label
          >Category<select v-model="row.category">
            <option>Fee</option>
            <option>Security</option>
          </select></label
        >
      </div>
      <div class="month-choices">
        <label
          v-for="(label, month) in [
            'Jan',
            'Feb',
            'Mar',
            'Apr',
            'May',
            'Jun',
            'Jul',
            'Aug',
            'Sep',
            'Oct',
            'Nov',
            'Dec',
          ]"
          :key="month"
          ><input v-model="row.months" type="checkbox" :value="month + 1" />{{ label }}</label
        >
      </div>
      <label class="checkbox-label"
        ><input v-model="row.discountable" type="checkbox" />Allow approved percentage
        discounts</label
      ><label class="checkbox-label"
        ><input v-model="row.waivable" type="checkbox" />Allow an individually approved full
        waiver</label
      ><button
        v-if="form.lines.length > 1"
        type="button"
        class="text-link"
        @click="form.lines.splice(index, 1)"
      >
        Remove charge
      </button>
    </fieldset>
    <button type="button" class="button secondary" @click="form.lines.push(line())">
      Add charge</button
    ><label
      >Approval reason<textarea
        v-model="form.reason"
        :required="Boolean(form.supersedes)"
        minlength="10"
      /></label
    ><button class="button primary" :disabled="busy">
      {{ busy ? 'Approving…' : 'Approve policy' }}
    </button>
  </form>
</template>

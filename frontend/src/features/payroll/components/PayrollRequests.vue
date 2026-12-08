<script setup lang="ts">
import { computed, reactive, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import { money, schoolToday } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { PayrollRequest, PayrollWorkspace } from '../types';
const props = defineProps<{ workspace: PayrollWorkspace }>();
const emit = defineEmits<{ saved: [] }>();
const session = useSession(),
  command = useCommand(),
  kind = ref('Advance');
const form = reactive({
  employee: '',
  amount: '',
  installment: '',
  posting_date: schoolToday(session.campus?.timezone),
  first_period: '',
  source_run: '',
  target_period: '',
  kind: 'Earning',
  reason: '',
});
const reviewReason = ref('');
const canReview = computed(() =>
  props.workspace.roles.some((r) => ['Owner', 'Principal'].includes(r)),
);
async function save() {
  const payload = {
    campus: session.selected,
    employee: form.employee,
    amount: form.amount,
    reason: form.reason,
    ...(kind.value === 'Advance'
      ? {
          installment: form.installment,
          posting_date: form.posting_date,
          first_period: form.first_period,
        }
      : kind.value === 'Deposit Return'
      ? { posting_date: form.posting_date }
      : { source_run: form.source_run, target_period: form.target_period, kind: form.kind }),
  };
  if (
    await command.send(
      kind.value === 'Advance'
        ? 'payroll.advance'
        : kind.value === 'Deposit Return'
        ? 'payroll.deposit_return'
        : 'payroll.adjustment',
      payload,
    )
  ) {
    form.reason = '';
    emit('saved');
  }
}
async function review(row: PayrollRequest, kind: string, action: string) {
  if (
    await command.send('payroll.review_request', {
      campus: session.selected,
      kind,
      record: row.name,
      expected_revision: row.revision,
      action,
      reason: reviewReason.value,
    })
  )
    emit('saved');
}
</script>
<template>
  <section class="section-panel commerce-form homework-form">
    <h2>Advances, deposit returns & corrections</h2>
    <NoticeBanner :message="command.error.value" kind="error" />
    <details>
      <summary>Request a payroll settlement</summary>
      <form class="homework-form" @submit.prevent="save">
        <div class="form-grid">
          <label
            >Request type<select v-model="kind">
              <option>Advance</option>
              <option>Adjustment</option>
              <option>Deposit Return</option>
            </select></label
          ><label
            >Employee<select v-model="form.employee" required>
              <option value="">Choose employee</option>
              <option v-for="e in workspace.employees" :key="e.employee" :value="e.employee">
                {{ e.employee_name }}
              </option>
            </select></label
          ><label
            >Amount (PKR)<input v-model="form.amount" type="number" min="0.01" step="0.01" required
          /></label>
          <template v-if="kind === 'Advance'"
            ><label
              >Monthly recovery (PKR)<input
                v-model="form.installment"
                type="number"
                min="0.01"
                step="0.01"
                required /></label
            ><label
              >Advance payment date<input v-model="form.posting_date" type="date" required /></label
            ><label
              >First recovery month<input
                v-model="form.first_period"
                type="month"
                required /></label
          ></template>
          <template v-else-if="kind === 'Deposit Return'"
            ><label
              >Deposit return date<input v-model="form.posting_date" type="date" required
            /></label>
            <p class="form-help">
              Available after an approved exit and final salary payment. Another owner or principal
              must verify the settlement; the return cannot exceed the employee's deposit liability.
            </p></template
          >
          <template v-else
            ><label
              >Original payroll<select v-model="form.source_run" required>
                <option value="">Choose posted payroll</option>
                <option
                  v-for="r in workspace.runs.filter((r) => ['Posted', 'Paid'].includes(r.state))"
                  :key="r.name"
                  :value="r.name"
                >
                  {{ r.period }} · version {{ r.version }}
                </option>
              </select></label
            ><label
              >Correction month<input v-model="form.target_period" type="month" required /></label
            ><label
              >Correction type<select v-model="form.kind">
                <option>Earning</option>
                <option>Deduction</option>
              </select></label
            ></template
          >
        </div>
        <label
          >Request reason<textarea
            v-model="form.reason"
            :minlength="kind === 'Deposit Return' ? 15 : 5"
            maxlength="500"
            required
          /></label
        ><button class="button secondary" :disabled="command.busy.value">
          Submit for independent review
        </button>
      </form>
    </details>
    <label v-if="canReview" class="correction-field"
      >Request review reason<input v-model="reviewReason" minlength="5" maxlength="500"
    /></label>
    <div class="data-table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Employee / request</th>
            <th>Amount</th>
            <th>Month</th>
            <th>State</th>
            <th>Review</th>
          </tr>
        </thead>
        <tbody>
          <template
            v-for="group in [
              { kind: 'Deposit Return', rows: workspace.deposit_returns || [] },
              { kind: 'Advance', rows: workspace.advances },
              { kind: 'Adjustment', rows: workspace.adjustments },
            ]"
            :key="group.kind"
            ><tr v-for="r in group.rows" :key="r.name">
              <td>
                {{ workspace.employees.find((e) => e.employee === r.employee)?.employee_name
                }}<small class="block-note">{{ group.kind }} · {{ r.reason }}</small>
              </td>
              <td>
                {{ money(r.amount)
                }}<small v-if="r.installment" class="block-note"
                  >{{ money(r.installment) }}/month</small
                >
              </td>
              <td>{{ r.first_period || r.target_period || r.posting_date }}</td>
              <td>{{ r.state }}</td>
              <td>
                <div
                  v-if="canReview && r.requested_by !== workspace.user && r.state === 'Pending'"
                  class="form-actions"
                >
                  <button
                    class="button secondary"
                    :disabled="command.busy.value || reviewReason.length < 5"
                    @click="review(r, group.kind, 'Approve')"
                  >
                    {{ group.kind !== 'Adjustment' ? 'Approve & post payment' : 'Approve' }}</button
                  ><button
                    class="button quiet"
                    :disabled="command.busy.value || reviewReason.length < 5"
                    @click="review(r, group.kind, 'Reject')"
                  >
                    Reject
                  </button>
                </div>
                <button
                  v-else-if="
                    canReview &&
                    r.requested_by !== workspace.user &&
                    group.kind !== 'Adjustment' &&
                    r.state === 'Paid'
                  "
                  class="button quiet"
                  :disabled="command.busy.value || reviewReason.length < 5"
                  @click="review(r, group.kind, 'Reverse')"
                >
                  {{
                    group.kind === 'Advance'
                      ? 'Reverse unrecovered advance'
                      : 'Reverse deposit return'
                  }}</button
                ><span v-else>—</span>
              </td>
            </tr></template
          >
          <tr
            v-if="
              !workspace.advances.length &&
              !workspace.adjustments.length &&
              !workspace.deposit_returns?.length
            "
          >
            <td colspan="5" class="table-empty">No salary advance or correction requests.</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

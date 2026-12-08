<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { RouterLink, useRoute } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { money, schoolToday } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { RunDetail } from '../types';
const session = useSession(),
  route = useRoute(),
  data = useResource<RunDetail>(),
  command = useCommand();
const reason = ref(''),
  postingDate = ref(schoolToday(session.campus?.timezone)),
  paymentReference = ref(''),
  success = ref('');
const canAct = computed(
  () =>
    data.data.value &&
    ((data.data.value.can_approve &&
      ['Prepared', 'Posted', 'Paid'].includes(data.data.value.state)) ||
      (data.data.value.can_pay && data.data.value.state === 'Posted')),
);
async function load() {
  await data.load('payroll.detail', { campus: session.selected, run: route.params.run });
}
async function review(action: string) {
  if (
    await command.send('payroll.review', {
      campus: session.selected,
      run: data.data.value?.name,
      expected_revision: data.data.value?.revision,
      action,
      reason: reason.value,
      ...(action === 'Pay'
        ? { posting_date: postingDate.value, payment_reference: paymentReference.value }
        : {}),
    })
  ) {
    success.value =
      action === 'Approve'
        ? 'Payroll approved. Salary slips and the accrual journal are posted.'
        : action === 'Pay'
        ? 'Payroll payment posted.'
        : action === 'Reverse'
        ? 'Payroll reversed. Original records remain in the history.'
        : 'Preview rejected.';
    reason.value = '';
    await load();
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    :title="data.data.value ? 'Payroll · ' + data.data.value.period : 'Payroll review'"
    description="Follow every salary back to approved school records."
    ><RouterLink class="button secondary" to="/payroll">All payroll</RouterLink></PageHeading
  >
  <NoticeBanner :message="command.error.value" kind="error" /><NoticeBanner :message="success" />
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value">
      <section class="section-panel commerce-form homework-form">
        <div class="section-title-row">
          <h2>{{ data.data.value.state }}</h2>
          <span class="eyebrow"
            >Version {{ data.data.value.version }} · {{ data.data.value.preview.proration }}</span
          >
        </div>
        <p>
          Prepared by {{ data.data.value.prepared_by
          }}<span v-if="data.data.value.approved_by">
            · Approved by {{ data.data.value.approved_by }}</span
          >
        </p>
        <div class="form-grid">
          <div>
            <span class="eyebrow">Gross pay</span>
            <h2>{{ money(data.data.value.preview.totals.gross) }}</h2>
          </div>
          <div>
            <span class="eyebrow">Deductions</span>
            <h2>{{ money(data.data.value.preview.totals.deductions) }}</h2>
          </div>
          <div>
            <span class="eyebrow">Net pay</span>
            <h2>{{ money(data.data.value.preview.totals.net) }}</h2>
          </div>
        </div>
        <p v-if="data.data.value.accrual_entry" class="form-help">
          Accrual: {{ data.data.value.accrual_entry
          }}<span v-if="data.data.value.payment_entry">
            · Payment: {{ data.data.value.payment_entry }} ·
            {{ data.data.value.payment_reference }}</span
          >
        </p>
      </section>
      <section
        v-for="row in data.data.value.preview.rows"
        :key="row.employee"
        class="section-panel commerce-form homework-form"
      >
        <div class="section-title-row">
          <h2>{{ row.employee_name }}</h2>
          <strong>{{ money(row.net) }} net</strong>
        </div>
        <p class="form-help">
          {{ row.payment_days }} paid days / {{ row.total_working_days }} ·
          {{ row.absent_days }} absent days · {{ row.leave_without_pay }} unpaid leave days
        </p>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Earned basic</th>
                <th>Deposit</th>
                <th>Advance</th>
                <th>Transport</th>
                <th>Withholding</th>
                <th>Corrections</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>{{ money(row.earned_basic) }}</td>
                <td>{{ money(row.amounts.deposit) }}</td>
                <td>{{ money(row.amounts.advance) }}</td>
                <td>{{ money(row.amounts.transport) }}</td>
                <td>{{ money(row.amounts.tax) }}</td>
                <td>
                  + {{ money(row.amounts.adjustment_earning) }} / −
                  {{ money(row.amounts.adjustment_deduction) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <details>
          <summary>Approved sources & salary slip</summary>
          <p>Deposit held before this run: {{ money(row.deposit_collected) }}</p>
          <p>Withholding review: {{ row.tax_review.reason }}</p>
          <ul>
            <li v-for="s in row.segments" :key="s.contract">
              {{ s.from_date }} to {{ s.to_date }} · {{ money(s.basic_salary) }} monthly basic ·
              {{ s.payable_days }} payable days · contract {{ s.contract }}
            </li>
            <li v-for="a in row.advances" :key="a.advance">
              Advance {{ a.advance }} · {{ money(a.amount) }} recovery
            </li>
            <li v-for="a in row.adjustments" :key="a.name">
              {{ a.kind }} correction · {{ money(a.amount) }} · {{ a.reason }} · original payroll
              {{ a.source_run }}
            </li>
          </ul>
          <p v-if="data.data.value.native_documents.find((n) => n.employee === row.employee)">
            Salary slip:
            {{
              data.data.value.native_documents.find((n) => n.employee === row.employee)?.salary_slip
            }}
          </p>
          <p v-else class="form-help">
            Salary slips are created when the independent reviewer approves this preview.
          </p>
        </details>
      </section>
      <section v-if="canAct" class="section-panel commerce-form homework-form">
        <h2>Review & disbursement</h2>
        <label class="correction-field"
          >Review or reversal reason<textarea
            v-model="reason"
            minlength="5"
            maxlength="500"
            required
          />
        </label>
        <div
          v-if="data.data.value.state === 'Prepared' && data.data.value.can_approve"
          class="form-actions"
        >
          <button
            class="button primary"
            :disabled="command.busy.value || reason.length < 5"
            @click="review('Approve')"
          >
            Approve & post payroll</button
          ><button
            class="button secondary"
            :disabled="command.busy.value || reason.length < 5"
            @click="review('Reject')"
          >
            Reject preview
          </button>
        </div>
        <form
          v-if="data.data.value.state === 'Posted' && data.data.value.can_pay"
          class="homework-form"
          @submit.prevent="review('Pay')"
        >
          <div class="form-grid">
            <label>Payment date<input v-model="postingDate" type="date" required /></label
            ><label
              >Payment reference<input
                v-model="paymentReference"
                minlength="3"
                maxlength="100"
                required
            /></label>
          </div>
          <button class="button primary" :disabled="command.busy.value || reason.length < 5">
            Post payroll payment
          </button>
        </form>
        <details
          v-if="['Posted', 'Paid'].includes(data.data.value.state) && data.data.value.can_approve"
        >
          <summary>Reverse this payroll</summary>
          <p>
            Reversal cancels the payment, salary slips and accrual through the accounting workflow.
            Later dependent payroll or locked accounts must be resolved first.
          </p>
          <button
            class="button secondary"
            :disabled="command.busy.value || reason.length < 5"
            @click="review('Reverse')"
          >
            Reverse payroll with reason
          </button>
        </details>
      </section>
      <p v-else-if="data.data.value.state === 'Prepared'" class="section-panel commerce-form">
        This preview is waiting for an independent owner or principal to review it.
      </p>
    </template></RequestState
  >
</template>

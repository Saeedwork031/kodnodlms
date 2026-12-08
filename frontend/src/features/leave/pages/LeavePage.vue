<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { LeaveRequest, LeaveWorkspace } from '../types';
const session = useSession(),
  data = useResource<LeaveWorkspace>(),
  command = useCommand(),
  adding = ref(false),
  reviewReason = ref('');
const form = reactive({
  employee: '',
  leave_kind: 'Paid',
  from_date: '',
  to_date: '',
  duration: 'Full days',
  half_day_date: '',
  hours: '',
  reason: '',
});
const eligible = computed(() => data.data.value?.employees.filter((e) => e.can_request) || []);
async function load() {
  const result = await data.load('leave.workspace', { campus: session.selected });
  if (result && !form.employee)
    form.employee = result.employees.find((e) => e.user === session.state.user)?.employee || '';
}
async function save() {
  if (
    await command.send('leave.request', {
      campus: session.selected,
      employee: form.employee,
      leave_kind: form.leave_kind,
      from_date: form.from_date,
      to_date: form.duration === 'Hours' ? form.from_date : form.to_date,
      half_day: form.duration === 'Half day',
      half_day_date: form.duration === 'Half day' ? form.half_day_date : null,
      hours: form.duration === 'Hours' ? form.hours : 0,
      reason: form.reason,
    })
  ) {
    adding.value = false;
    session.dirty = false;
    await load();
  }
}
function actions(row: LeaveRequest) {
  const me = session.state.user,
    employee = data.data.value?.employees.find((e) => e.employee === row.employee),
    own = me === row.requested_by || me === employee?.user,
    manager = me === row.manager && !own;
  const hr = data.data.value?.can_validate && !own && me !== row.manager_approved_by;
  const values: string[] = [];
  if (own && ['Pending', 'Manager Approved'].includes(row.state)) values.push('Withdraw');
  if (manager && row.state === 'Pending') values.push('Manager Approve');
  if ((manager || hr) && ['Pending', 'Manager Approved'].includes(row.state)) values.push('Reject');
  if (hr && row.state === 'Manager Approved') values.push('Validate');
  if (hr && row.state === 'Validated') values.push('Cancel');
  return values;
}
async function review(row: LeaveRequest, action: string) {
  if (
    await command.send('leave.review', {
      campus: session.selected,
      request: row.name,
      expected_revision: row.revision,
      action,
      reason: reviewReason.value,
    })
  ) {
    reviewReason.value = '';
    await load();
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Time off, thoughtfully planned."
    description="Request leave, review your team and see what is ready for payroll."
    ><button v-if="eligible.length" class="button primary" @click="adding = true">
      Request time off
    </button></PageHeading
  >
  <NoticeBanner :message="command.error.value" kind="error" />
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value">
      <section v-if="data.data.value.employees.length" class="section-panel commerce-form">
        <h2>Paid leave balances</h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Employee / leave year</th>
                <th>Allocated</th>
                <th>Validated</th>
                <th>Reserved</th>
                <th>Available days</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="employee in data.data.value.employees" :key="employee.employee">
                <td>
                  {{ employee.employee_name
                  }}<small class="block-note"
                    >{{ employee.balance.year_start }}–{{ employee.balance.year_end }}</small
                  >
                </td>
                <template v-if="employee.balance.configured"
                  ><td>{{ Number(employee.balance.allocated) }}</td>
                  <td>{{ Number(employee.balance.used) }}</td>
                  <td>{{ Number(employee.balance.reserved) }}</td>
                  <td>
                    <strong>{{ Number(employee.balance.available) }}</strong>
                  </td></template
                >
                <td v-else colspan="4">Staff policy is not configured.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <form
        v-if="adding"
        class="section-panel commerce-form homework-form"
        @submit.prevent="save"
        @input="session.dirty = true"
      >
        <div class="section-title-row">
          <h2>Request time off</h2>
          <button class="button quiet" type="button" @click="adding = false">Close</button>
        </div>
        <div class="form-grid">
          <label
            >Employee<select v-model="form.employee" required>
              <option value="">Choose employee</option>
              <option v-for="e in eligible" :key="e.employee" :value="e.employee">
                {{ e.employee_name }}
              </option>
            </select></label
          ><label
            >Leave type<select v-model="form.leave_kind">
              <option>Paid</option>
              <option>Unpaid</option>
            </select></label
          >
        </div>
        <div class="form-grid">
          <label
            >Duration<select v-model="form.duration">
              <option>Full days</option>
              <option>Half day</option>
              <option>Hours</option>
            </select></label
          ><label>From date<input v-model="form.from_date" type="date" required /></label>
        </div>
        <div class="form-grid">
          <label v-if="form.duration !== 'Hours'"
            >To date<input v-model="form.to_date" type="date" required /></label
          ><label v-if="form.duration === 'Half day'"
            >Half-day date<input v-model="form.half_day_date" type="date" required /></label
          ><label v-if="form.duration === 'Hours'"
            >Leave hours<input
              v-model="form.hours"
              type="number"
              step="0.25"
              min="0.25"
              max="12"
              required
          /></label>
        </div>
        <label
          >Reason<textarea v-model="form.reason" minlength="5" maxlength="500" required />
        </label>
        <p class="form-help">
          Pending paid requests reserve entitlement. A manager approves first, then a different HR
          reviewer validates the leave. Split requests at your school's leave-year boundary.
        </p>
        <button class="button primary" :disabled="command.busy.value">Send leave request</button>
      </form>
      <section class="section-panel commerce-form homework-form">
        <div class="section-title-row">
          <h2>Leave requests</h2>
          <span class="eyebrow">{{ data.data.value.requests.length }} visible requests</span>
        </div>
        <label v-if="data.data.value.requests.some((row) => actions(row).length)"
          >Action reason<input
            v-model="reviewReason"
            minlength="5"
            maxlength="500"
            placeholder="Explain this decision"
        /></label>
        <p v-if="!data.data.value.requests.length">
          No requests to review. Your own leave and your assigned team's requests appear here.
        </p>
        <article v-for="row in data.data.value.requests" :key="row.name" class="contract-entry">
          <div class="section-title-row">
            <h3>{{ row.employee_name }}</h3>
            <strong>{{ row.state }}</strong>
          </div>
          <p>
            {{ row.leave_kind }} · {{ row.from_date
            }}{{ row.to_date !== row.from_date ? ' to ' + row.to_date : '' }} ·
            {{ row.hours ? row.hours + ' hours' : row.requested_days + ' days' }}
          </p>
          <p>{{ row.reason }}</p>
          <small class="block-note"
            >Manager: {{ row.manager
            }}<span v-if="row.validated_by"> · HR: {{ row.validated_by }}</span></small
          >
          <div class="form-actions">
            <button
              v-for="action in actions(row)"
              :key="action"
              :class="[
                'button',
                action === 'Reject' || action === 'Cancel' ? 'secondary' : 'primary',
              ]"
              :disabled="command.busy.value || reviewReason.length < 5"
              @click="review(row, action)"
            >
              {{ action }}
            </button>
          </div>
        </article>
      </section>
    </template></RequestState
  >
</template>

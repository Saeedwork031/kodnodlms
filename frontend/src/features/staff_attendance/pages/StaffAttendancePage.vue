<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { schoolToday } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { Register, StaffMonth } from '../types';
const session = useSession(),
  data = useResource<Register>(),
  month = useResource<StaffMonth>(),
  command = useCommand();
const day = ref(schoolToday(session.campus?.timezone)),
  period = ref(day.value.slice(0, 7)),
  reason = ref(''),
  monthReason = ref('');
const draft = ref<Record<string, string>>({});
const canFinalize = computed(() =>
  session.campus?.roles.some((r) => ['Owner', 'Principal'].includes(r)),
);
async function load() {
  const result = await data.load('staff_attendance.register', {
    campus: session.selected,
    attendance_date: day.value,
  });
  if (result)
    draft.value = Object.fromEntries(
      result.entries.map((row) => [row.employee, row.status || 'Present']),
    );
}
async function loadMonth() {
  await month.load('staff_attendance.month', { campus: session.selected, period: period.value });
}
async function save() {
  const entries = data.data.value?.entries
    .filter((r) => !r.attendance?.leave_application)
    .map((r) => ({ employee: r.employee, status: draft.value[r.employee] }));
  if (
    await command.send('staff_attendance.mark', {
      campus: session.selected,
      attendance_date: data.data.value?.date,
      expected_revision: data.data.value?.revision,
      entries,
      reason: reason.value,
    })
  ) {
    session.dirty = false;
    reason.value = '';
    await load();
    if (month.data.value) await loadMonth();
  }
}
async function transition(action: string) {
  if (
    await command.send('staff_attendance.transition', {
      campus: session.selected,
      period: month.data.value?.period,
      expected_revision: month.data.value?.revision,
      action,
      reason: monthReason.value,
    })
  ) {
    monthReason.value = '';
    await loadMonth();
    await load();
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="A clear record of staff time."
    description="Verify working days and leave before the monthly payroll review."
    ><RouterLink class="button secondary" to="/employees">Employees</RouterLink></PageHeading
  >
  <NoticeBanner :message="command.error.value" kind="error" />
  <form class="form-actions" @submit.prevent="load">
    <label>Attendance date<input v-model="day" type="date" required /></label
    ><button class="button secondary" :disabled="data.loading.value">Open register</button>
  </form>
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value">
      <section class="section-panel commerce-form homework-form">
        <div class="section-title-row">
          <h2>{{ data.data.value.date }}</h2>
          <span class="eyebrow"
            >{{ data.data.value.state }} · revision {{ data.data.value.revision }}</span
          >
        </div>
        <p v-if="data.data.value.holiday">
          This date is a scheduled holiday. No workday entry is needed.
        </p>
        <form v-else @submit.prevent="save" @input="session.dirty = true">
          <p class="form-help">
            Unmarked rows start as a draft. They count only after you save the register. Validated
            leave controls its own entries.
          </p>
          <div class="data-table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Employee</th>
                  <th>Recorded</th>
                  <th>Attendance</th>
                  <th>Working hours</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="row in data.data.value.entries" :key="row.employee">
                  <td>{{ row.employee_name }}</td>
                  <td>{{ row.status || 'Not marked' }}</td>
                  <td>
                    <span v-if="row.attendance?.leave_application"
                      >{{ row.status }} · validated leave</span
                    ><select
                      v-else
                      v-model="draft[row.employee]"
                      :aria-label="'Attendance for ' + row.employee_name"
                      :disabled="data.data.value.state !== 'Open'"
                    >
                      <option>Present</option>
                      <option>Absent</option>
                      <option>Half Day</option>
                    </select>
                  </td>
                  <td>{{ row.attendance?.working_hours ?? '—' }}</td>
                </tr>
                <tr v-if="!data.data.value.entries.length">
                  <td colspan="4" class="table-empty">No employees are eligible on this date.</td>
                </tr>
              </tbody>
            </table>
          </div>
          <template
            v-if="
              data.data.value.state === 'Open' &&
              data.data.value.entries.some((r) => !r.attendance?.leave_application)
            "
            ><label
              >Register or correction reason<input
                v-model="reason"
                minlength="5"
                maxlength="500"
                required /></label
            ><button
              class="button primary"
              :disabled="command.busy.value || day !== data.data.value.date"
            >
              Save staff register
            </button></template
          >
        </form>
      </section>
    </template></RequestState
  >
  <section class="section-panel commerce-form homework-form">
    <h2>Monthly review</h2>
    <form class="form-actions" @submit.prevent="loadMonth">
      <label>Month<input v-model="period" type="month" required /></label
      ><button class="button secondary">Review month</button>
    </form>
    <RequestState :loading="month.loading.value" :error="month.error.value" @retry="loadMonth"
      ><template v-if="month.data.value"
        ><p>
          <strong>{{ month.data.value.state }}</strong> ·
          {{ month.data.value.rows.length }} eligible employees<span
            v-if="month.data.value.finalized_by"
          >
            · Reviewed by {{ month.data.value.finalized_by }}</span
          >
        </p>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Employee</th>
                <th>Working days</th>
                <th>Missing entries</th>
                <th>Validated leave</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in month.data.value.rows" :key="row.employee">
                <td>{{ row.employee_name }}</td>
                <td>{{ row.working_days }}</td>
                <td>{{ row.missing_days }}</td>
                <td>{{ row.leave.length }} requests</td>
              </tr>
            </tbody>
          </table>
        </div>
        <ul v-if="month.data.value.exceptions.length" class="validation-list">
          <li v-for="(issue, i) in month.data.value.exceptions" :key="i">
            {{ issue.employee_name }} · {{ issue.code.replaceAll('_', ' ').toLowerCase() }} ·
            {{ issue.dates.join(', ') }}
          </li>
        </ul>
        <p v-else class="form-help">
          Attendance and approved contracts cover every eligible working day.
        </p>
        <form
          v-if="canFinalize && ['Open', 'Finalized'].includes(month.data.value.state)"
          class="homework-form"
          @submit.prevent="transition(month.data.value.state === 'Open' ? 'Finalize' : 'Reopen')"
        >
          <label>Review reason<textarea v-model="monthReason" minlength="5" required /></label
          ><button
            class="button primary"
            :disabled="
              command.busy.value ||
              period !== month.data.value.period ||
              (month.data.value.state === 'Open' && !!month.data.value.exceptions.length)
            "
          >
            {{
              month.data.value.state === 'Open'
                ? 'Finalize month for payroll'
                : 'Reopen for correction'
            }}
          </button>
          <p class="form-help">
            Finalization is available after month end. Submitted payroll requires a separate
            adjustment.
          </p>
        </form></template
      ></RequestState
    >
  </section>
</template>

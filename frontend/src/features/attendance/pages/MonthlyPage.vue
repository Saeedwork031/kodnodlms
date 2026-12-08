<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { schoolToday } from '@/shared/formatters';
import type { SchoolClass } from '@/shared/contracts';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import ReportingPolicy from '../components/ReportingPolicy.vue';
interface Monthly {
  month: string;
  days: string[];
  definition: string;
  students: {
    student: string;
    student_name: string;
    roll_number: number;
    present: number;
    late: number;
    absent: number;
    excused: number;
    unmarked: number;
    eligible_days: number;
    reporting_days: number;
    credited_days: number;
    policy_unconfigured_days: number;
    attendance_percent: number | null;
  }[];
}
const session = useSession();
const classes = useResource<SchoolClass[]>();
const report = useResource<Monthly>();
const selected = ref('');
const month = ref(schoolToday().slice(0, 7));
async function load() {
  if (selected.value)
    await report.load('attendance.monthly', {
      campus: session.selected,
      school_class: selected.value,
      month: month.value,
    });
}
onMounted(async () => {
  const result = await classes.load('school.classes', { campus: session.selected });
  selected.value = result?.[0]?.name || '';
  await load();
});
</script>
<template>
  <PageHeading
    title="Every school day adds up."
    description="A monthly view that makes missing registers easy to find."
    ><RouterLink class="button secondary" to="/attendance">Daily register</RouterLink></PageHeading
  >
  <form class="date-range list-toolbar" @submit.prevent="load">
    <label
      >Class<select v-model="selected" required>
        <option v-for="c in classes.data.value" :key="c.name" :value="c.name">
          {{ c.class_name }}
        </option>
      </select></label
    ><label>Month<input v-model="month" type="month" required /></label
    ><button class="button primary">Show report</button>
  </form>
  <ReportingPolicy v-if="!session.state.support_read_only" @saved="load" />
  <RequestState
    :loading="report.loading.value || classes.loading.value"
    :error="report.error.value || classes.error.value"
    @retry="load"
    ><template v-if="report.data.value"
      ><div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Student</th>
              <th>Eligible days</th>
              <th>Physically present</th>
              <th>Late</th>
              <th>Absent</th>
              <th>Excused</th>
              <th>Unmarked</th>
              <th>Attendance</th>
              <th>Percentage basis</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in report.data.value.students" :key="s.student">
              <td>
                <RouterLink class="student-name-link" :to="`/students/${s.student}`">{{
                  s.student_name
                }}</RouterLink>
              </td>
              <td>{{ s.eligible_days }}</td>
              <td>{{ s.present }}</td>
              <td>{{ s.late }}</td>
              <td>{{ s.absent }}</td>
              <td>{{ s.excused }}</td>
              <td>
                <span :class="['badge', s.unmarked ? 'pending' : 'success']">{{ s.unmarked }}</span>
              </td>
              <td>{{ s.attendance_percent === null ? '—' : `${s.attendance_percent}%` }}</td>
              <td>
                {{
                  s.policy_unconfigured_days
                    ? `${s.policy_unconfigured_days} days need a policy`
                    : `${s.credited_days} credited / ${s.reporting_days} eligible`
                }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="form-help">{{ report.data.value.definition }}</p></template
    ></RequestState
  >
</template>

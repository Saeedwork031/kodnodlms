<script setup lang="ts">
import { onMounted, ref, watch } from 'vue';
import { RouterLink, useRouter } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { schoolToday } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { ReportWorkspace } from '../types';
const session = useSession(),
  data = useResource<ReportWorkspace>(),
  command = useCommand(),
  router = useRouter();
const report = ref(''),
  campuses = ref([session.selected]),
  start = ref(schoolToday(session.campus?.timezone)),
  end = ref(start.value);
watch(report, () => {
  campuses.value = [session.selected];
});
async function load() {
  await data.load('reporting.workspace', { campus: session.selected });
}
async function create() {
  const result = await command.send<{ job: string }>('reporting.create', {
    campus: session.selected,
    query: {
      report: report.value,
      campuses: campuses.value,
      starts_on: start.value,
      ends_on: end.value,
    },
  });
  if (result) await router.push('/reports/' + result.job);
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Decisions backed by school records."
    description="Generate a dated report, review its source rows and keep a private CSV export."
  />
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value">
      <form class="section-panel commerce-form homework-form" @submit.prevent="create">
        <h2>Choose a report</h2>
        <NoticeBanner :message="command.error.value" kind="error" /><label
          >Report type<select v-model="report" required>
            <option value="">Choose report</option>
            <option v-for="kind in data.data.value.reports" :key="kind">{{ kind }}</option>
          </select></label
        >
        <div class="form-grid two">
          <label>From date<input v-model="start" type="date" required /></label
          ><label>Through date<input v-model="end" type="date" required :min="start" /></label>
        </div>
        <fieldset class="month-picker">
          <legend>Authorized campuses</legend>
          <label
            v-for="campus in data.data.value.campuses.filter((c) => c.reports.includes(report))"
            :key="campus.name"
            ><input
              v-model="campuses"
              type="checkbox"
              :value="campus.name"
              :disabled="campus.name === session.selected"
            />{{ campus.campus_name }}</label
          >
        </fieldset>
        <p class="form-help">
          Company and currency totals stay separate. Trial Balance covers the full legal company and
          requires access to all its campuses. Fee balances are current balances for invoices issued
          in the selected period.
        </p>
        <div>
          <button class="button primary" :disabled="command.busy.value || !report">
            Queue report
          </button>
        </div>
      </form>
      <section class="section-panel commerce-summary">
        <h2>Your report history</h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Report</th>
                <th>Dates</th>
                <th>State</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="job in data.data.value.jobs" :key="job.name">
                <td>
                  <RouterLink :to="'/reports/' + job.name">{{ job.query.report }}</RouterLink
                  ><small>{{ job.query.campuses.length }} campuses</small>
                </td>
                <td>{{ job.query.starts_on }} → {{ job.query.ends_on }}</td>
                <td>
                  {{ job.state }}<small>{{ job.last_error }}</small>
                </td>
                <td>{{ job.creation }}</td>
              </tr>
              <tr v-if="!data.data.value.jobs.length">
                <td colspan="4" class="table-empty">No reports requested yet.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template></RequestState
  >
</template>

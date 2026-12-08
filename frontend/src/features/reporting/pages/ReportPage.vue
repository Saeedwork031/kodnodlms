<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue';
import { RouterLink, useRoute } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { downloadFile } from '@/shared/api/client';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import { columnLabel, type ReportDetail } from '../types';
const session = useSession(),
  route = useRoute(),
  data = useResource<ReportDetail>(),
  command = useCommand();
const reason = ref(''),
  downloadError = ref(''),
  downloading = ref(false);
const printPreview = () => window.print();
let timer: ReturnType<typeof setInterval> | undefined;
async function load() {
  await data.load('reporting.detail', { campus: session.selected, job: String(route.params.job) });
}
async function cancel() {
  const result = await command.send('reporting.cancel', {
    campus: session.selected,
    job: String(route.params.job),
    reason: reason.value,
  });
  if (result) await load();
}
async function download() {
  downloading.value = true;
  downloadError.value = '';
  try {
    await downloadFile(
      'reporting.download',
      { campus: session.selected, job: String(route.params.job) },
      'daymark-' + String(route.params.job) + '.csv',
    );
  } catch (error) {
    downloadError.value =
      error instanceof Error ? error.message : 'Download failed. Refresh and try again.';
  } finally {
    downloading.value = false;
  }
}
onMounted(async () => {
  await load();
  timer = setInterval(() => {
    if (['Queued', 'Running'].includes(data.data.value?.state || '') && !data.loading.value)
      void load();
  }, 5000);
});
onBeforeUnmount(() => {
  if (timer) clearInterval(timer);
});
</script>
<template>
  <PageHeading
    :title="data.data.value?.query.report || 'School report'"
    description="Saved filters and source totals remain attached to this export."
    ><RouterLink class="button quiet" to="/reports">All reports</RouterLink></PageHeading
  >
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value">
      <section class="section-panel commerce-summary">
        <h2>{{ data.data.value.state }}</h2>
        <p>
          {{ data.data.value.query.starts_on }} → {{ data.data.value.query.ends_on }} ·
          {{ data.data.value.query.campuses.length }} authorized campuses
        </p>
        <NoticeBanner
          :message="data.data.value.last_error || command.error.value || downloadError"
          kind="error"
        />
        <p v-if="['Queued', 'Running'].includes(data.data.value.state)" class="form-help">
          The scheduled worker prepares this report. Progress refreshes every five seconds. Leaving
          the page will keep the job running.
        </p>
        <form
          v-if="['Queued', 'Running'].includes(data.data.value.state)"
          class="form-actions"
          @submit.prevent="cancel"
        >
          <label
            >Cancellation reason<input
              v-model="reason"
              required
              minlength="5"
              maxlength="500" /></label
          ><button class="button quiet" :disabled="command.busy.value">Cancel report</button>
        </form>
        <div class="form-actions">
          <button class="button secondary" @click="load">Refresh report</button
          ><button
            v-if="data.data.value.state === 'Completed'"
            class="button primary"
            :disabled="downloading"
            @click="download"
          >
            Download private CSV</button
          ><button
            v-if="data.data.value.state === 'Completed'"
            class="button quiet"
            @click="printPreview"
          >
            Print preview
          </button>
        </div>
      </section>
      <template v-if="data.data.value.summary"
        ><section class="section-panel commerce-summary">
          <h2>Source reconciliation</h2>
          <p>
            {{ data.data.value.summary.row_count }} rows · Generated
            {{ data.data.value.summary.generated_at }}
          </p>
          <p class="form-help">{{ data.data.value.summary.note }}</p>
          <div class="form-grid two">
            <div v-for="(count, state) in data.data.value.summary.state_counts" :key="state">
              <strong>{{ state }}</strong>
              <p>{{ count }}</p>
            </div>
          </div>
          <section
            v-for="total in data.data.value.summary.company_totals"
            :key="total.company + total.currency"
          >
            <h3>{{ total.company }} · {{ total.currency }}</h3>
            <dl class="form-grid two">
              <template v-for="(value, key) in total" :key="key"
                ><div v-if="!['company', 'currency'].includes(String(key))">
                  <dt>{{ columnLabel(String(key)) }}</dt>
                  <dd>{{ value }}</dd>
                </div></template
              >
            </dl>
          </section>
        </section>
        <section class="section-panel commerce-summary">
          <h2>Source rows</h2>
          <p class="form-help">
            Showing the first {{ data.data.value.summary.rows.length }} of
            {{ data.data.value.summary.row_count }} rows. The private CSV includes every generated
            row and its campus/company scope.
          </p>
          <div class="data-table-wrap" tabindex="0" aria-label="Scrollable report source rows">
            <table class="data-table">
              <thead>
                <tr>
                  <th v-for="column in data.data.value.summary.columns" :key="column">
                    {{ columnLabel(column) }}
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(row, index) in data.data.value.summary.rows" :key="index">
                  <td v-for="column in data.data.value.summary.columns" :key="column">
                    {{ row[column] === null ? '—' : row[column] }}
                  </td>
                </tr>
                <tr v-if="!data.data.value.summary.rows.length">
                  <td :colspan="data.data.value.summary.columns.length" class="table-empty">
                    No matching source records for these filters.
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section></template
      >
    </template></RequestState
  >
</template>

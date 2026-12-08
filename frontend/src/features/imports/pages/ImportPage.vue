<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';
import { RouterLink, useRoute } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { ImportDetail } from '../types';
const session = useSession(),
  route = useRoute(),
  data = useResource<ImportDetail>(),
  command = useCommand();
const offset = ref(0),
  reason = ref('');
const canReview = computed(() =>
  session.campus?.roles.some((r) => ['Owner', 'Principal'].includes(r)),
);
let timer: ReturnType<typeof setInterval> | undefined;
async function load() {
  await data.load('imports.detail', {
    campus: session.selected,
    batch: String(route.params.batch),
    offset: offset.value,
    limit: 50,
  });
}
async function review(action: string) {
  const current = data.data.value;
  if (!current) return;
  const result = await command.send('imports.review', {
    campus: session.selected,
    batch: current.batch,
    expected_revision: current.revision,
    action,
    reason: reason.value,
  });
  if (result) {
    reason.value = '';
    await load();
  }
}
async function page(change: number) {
  offset.value += change;
  await load();
}
onMounted(async () => {
  await load();
  timer = setInterval(() => {
    if (
      ['Queued', 'Running'].includes(data.data.value?.state || '') &&
      !data.loading.value &&
      !command.busy.value
    )
      void load();
  }, 5000);
});
onBeforeUnmount(() => {
  if (timer) clearInterval(timer);
});
</script>
<template>
  <PageHeading
    title="Review, then bring records in."
    description="Every input row keeps its result and source reference."
    ><RouterLink class="button quiet" to="/imports">All imports</RouterLink></PageHeading
  >
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value">
      <section class="section-panel commerce-summary">
        <h2>
          {{ data.data.value.kind }} · {{ data.data.value.source_system }} ·
          {{ data.data.value.state }}
        </h2>
        <p v-if="data.data.value.kind === 'Opening Balances'" class="form-help">
          Approval posts valid opening receivables through the accounting workflow. The uploader
          cannot approve their own financial batch. Pausing or cancelling retains invoices already
          posted.
        </p>
        <p>
          {{ data.data.value.total }} input rows · {{ data.data.value.counts.Accepted }} accepted ·
          {{ data.data.value.counts.Skipped }} already imported ·
          {{ data.data.value.counts.Rejected }} rejected · {{ data.data.value.counts.Ready }} ready
        </p>
        <p class="form-help">
          Last activity: {{ data.data.value.last_activity }}. Queued and running imports refresh
          every five seconds. A paused or cancelled import retains accepted records.
        </p>
        <NoticeBanner :message="data.data.value.last_error || ''" kind="error" /><NoticeBanner
          :message="command.error.value"
          kind="error"
        />
        <template v-if="canReview && !['Completed', 'Cancelled'].includes(data.data.value.state)"
          ><label
            >Import action reason<input v-model="reason" minlength="5" maxlength="500"
          /></label>
          <div class="form-actions">
            <button
              v-if="data.data.value.state === 'Draft'"
              class="button primary"
              :disabled="reason.length < 5 || command.busy.value || !data.data.value.counts.Ready"
              @click="review('Approve')"
            >
              Approve {{ data.data.value.counts.Ready }} valid rows</button
            ><button
              v-if="['Queued', 'Running'].includes(data.data.value.state)"
              class="button secondary"
              :disabled="reason.length < 5 || command.busy.value"
              @click="review('Pause')"
            >
              Pause after current chunk</button
            ><button
              v-if="data.data.value.state === 'Paused'"
              class="button primary"
              :disabled="reason.length < 5 || command.busy.value"
              @click="review('Resume')"
            >
              Resume remaining rows</button
            ><button
              class="button quiet"
              :disabled="reason.length < 5 || command.busy.value"
              @click="review('Cancel')"
            >
              Cancel remaining rows
            </button>
          </div></template
        >
        <p v-if="data.data.value.state === 'Draft'" class="form-help">
          Rejected rows will not be imported. Correct them in a new file using the same source
          system and external IDs. Successfully imported rows will be skipped on a later dry run.
        </p>
        <button class="button quiet" :disabled="data.loading.value" @click="load">
          Refresh progress
        </button>
      </section>
      <section class="section-panel commerce-summary">
        <h2>Row results</h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>CSV row / external ID</th>
                <th>Record / original dates</th>
                <th>Result</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in data.data.value.rows" :key="row.name">
                <td>
                  {{ row.row_number }}<small>{{ row.external_id || 'Missing ID' }}</small>
                </td>
                <td v-if="data.data.value.kind === 'Students'">
                  {{ row.normalized_data.first_name }} {{ row.normalized_data.last_name
                  }}<small
                    >Admitted {{ row.normalized_data.admission_date }} · enrolled
                    {{ row.normalized_data.enrollment_date }}</small
                  >
                </td>
                <td v-else-if="data.data.value.kind === 'Staff Attendance'">
                  {{ row.normalized_data.employee
                  }}<small
                    >{{ row.normalized_data.attendance_date }} ·
                    {{ row.normalized_data.status }}</small
                  >
                </td>
                <td v-else>
                  {{ row.normalized_data.student
                  }}<small
                    >{{ row.normalized_data.posting_date }} · PKR {{ row.normalized_data.amount }} ·
                    {{ row.normalized_data.source_reference }}</small
                  >
                </td>
                <td>{{ row.state }}</td>
                <td>
                  <span v-if="row.error">{{ row.error }}</span
                  ><RouterLink v-else-if="row.student" :to="'/students/' + row.student"
                    >Open student</RouterLink
                  ><span v-else-if="row.record_name"
                    >{{ row.record_type }} · {{ row.record_name }}</span
                  ><span v-else>Waiting for approved processing</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="form-actions">
          <button
            class="button secondary"
            :disabled="!offset || data.loading.value"
            @click="page(-50)"
          >
            Previous rows</button
          ><span
            >{{ offset + 1 }}–{{ Math.min(offset + 50, data.data.value.total) }} of
            {{ data.data.value.total }}</span
          ><button
            class="button secondary"
            :disabled="offset + 50 >= data.data.value.total || data.loading.value"
            @click="page(50)"
          >
            Next rows
          </button>
        </div>
      </section>
    </template></RequestState
  >
</template>

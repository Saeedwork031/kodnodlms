<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
interface Health {
  ready: boolean;
  checks: Record<string, boolean>;
  worker_last_seen: string | null;
  worker_age_seconds: number | null;
  scheduler_disabled: boolean;
  checked_at: string;
  messaging: string;
}
interface Workspace {
  health: Health;
  reports: {
    name: string;
    state: string;
    creation: string;
    started_at: string | null;
    last_error: string | null;
  }[];
  notification_counts: Record<string, number>;
  generated_at: string;
  outbox: {
    name: string;
    topic: string;
    state: string;
    attempts: number;
    next_attempt: string | null;
    last_error: string | null;
    creation: string;
  }[];
  imports: {
    name: string;
    source_system: string;
    state: string;
    total: number;
    last_activity: string;
    last_error: string | null;
  }[];
}
const session = useSession(),
  data = useResource<Workspace>(),
  command = useCommand(),
  reason = ref('');
async function load() {
  await data.load('operations.workspace', { campus: session.selected });
}
async function retry(event: string) {
  const result = await command.send('operations.retry', {
    campus: session.selected,
    event,
    reason: reason.value,
  });
  if (result) {
    reason.value = '';
    await load();
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Keep school work moving."
    description="Background processing and delivery health for your authorized campus."
    ><button class="button secondary" @click="load">Refresh status</button></PageHeading
  >
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value">
      <section class="section-panel commerce-summary">
        <h2>{{ data.data.value.health.ready ? 'Services responding' : 'Attention needed' }}</h2>
        <p class="form-help">
          Checked {{ data.data.value.health.checked_at }}. The scheduled worker must report within
          ten minutes.
        </p>
        <div class="form-grid two">
          <div v-for="(ok, name) in data.data.value.health.checks" :key="name">
            <strong>{{ String(name).replaceAll('_', ' ') }}</strong>
            <p>{{ ok ? 'Responding' : 'Unavailable or not yet confirmed' }}</p>
          </div>
        </div>
        <p>
          Last scheduled worker: {{ data.data.value.health.worker_last_seen || 'Not observed' }}
        </p>
        <p>{{ data.data.value.health.messaging }}</p>
      </section>
      <section class="section-panel commerce-summary">
        <h2>In-app delivery</h2>
        <p>
          {{ data.data.value.notification_counts.Delivered || 0 }} completed events ·
          {{ data.data.value.notification_counts.Pending || 0 }} pending ·
          {{ data.data.value.notification_counts.Failed || 0 }} failed
        </p>
        <p class="form-help">
          Completed means the local consumer finished; revoked recipients may have been skipped. It
          does not mean an email or SMS was sent.
        </p>
        <NoticeBanner :message="command.error.value" kind="error" /><label
          v-if="data.data.value.outbox.some((e) => e.state === 'Failed')"
          >Retry reason<input v-model="reason" minlength="5" maxlength="500"
        /></label>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Event / queued</th>
                <th>State / attempts</th>
                <th>Next attempt / detail</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="event in data.data.value.outbox" :key="event.name">
                <td>
                  {{ event.topic }}<small>{{ event.creation }}</small>
                </td>
                <td>{{ event.state }} · {{ event.attempts }}</td>
                <td>
                  {{ event.next_attempt || 'Awaiting next worker pass'
                  }}<small>{{ event.last_error }}</small>
                </td>
                <td>
                  <button
                    v-if="event.state === 'Failed'"
                    class="button quiet"
                    :disabled="reason.length < 5 || command.busy.value"
                    @click="retry(event.name)"
                  >
                    Retry delivery
                  </button>
                </td>
              </tr>
              <tr v-if="!data.data.value.outbox.length">
                <td colspan="4" class="table-empty">No pending or failed notification events.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <section class="section-panel commerce-summary">
        <h2>Your pending reports</h2>
        <p class="form-help">
          Review or cancel your queued reports. Failed reports retain their diagnostic reference.
        </p>
        <ul v-if="data.data.value.reports.length">
          <li v-for="job in data.data.value.reports" :key="job.name">
            <RouterLink :to="'/reports/' + job.name">{{ job.name }}</RouterLink>
            · {{ job.state }} · {{ job.started_at || job.creation }}
            <p v-if="job.last_error">{{ job.last_error }}</p>
          </li>
        </ul>
        <p v-else>No queued, running or failed reports.</p>
      </section>
      <section class="section-panel commerce-summary">
        <h2>Active imports</h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Source</th>
                <th>State / rows</th>
                <th>Last activity / detail</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="job in data.data.value.imports" :key="job.name">
                <td>
                  <RouterLink :to="'/imports/' + job.name">{{ job.source_system }}</RouterLink>
                </td>
                <td>{{ job.state }} · {{ job.total }}</td>
                <td>
                  {{ job.last_activity }}<small>{{ job.last_error }}</small>
                </td>
              </tr>
              <tr v-if="!data.data.value.imports.length">
                <td colspan="3" class="table-empty">No queued, running or paused imports.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template></RequestState
  >
</template>

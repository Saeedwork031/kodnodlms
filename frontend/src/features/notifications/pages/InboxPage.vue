<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import type { Notice } from '@/shared/contracts';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
interface Inbox {
  notices: Notice[];
  approvals: {
    kind: string;
    record: string;
    state: string;
    created_at: string;
    route: string;
    expires_at: string | null;
    expired: boolean;
  }[];
  muted_topics: string[];
  reassignable: { name: string; employee: string; manager: string; revision: number }[];
  managers: string[];
  external_channels: Record<string, string>;
}
const session = useSession(),
  data = useResource<Inbox>(),
  command = useCommand();
const muted = ref<string[]>([]),
  success = ref(''),
  request = ref(''),
  manager = ref(''),
  reason = ref('');
const topics = [
  { value: 'attendance.saved', label: 'My saved registers' },
  { value: 'attendance.absence', label: 'Child absence updates' },
  { value: 'payment.received', label: 'Receipt updates' },
  { value: 'homework.published', label: 'New homework' },
  { value: 'transport.changed', label: 'Transport changes' },
];
async function load() {
  const result = await data.load('notifications.workspace', { campus: session.selected });
  if (result) muted.value = result.muted_topics;
}
async function read(notice: Notice) {
  const result = await command.send('notifications.read', {
    campus: session.selected,
    notification: notice.name,
  });
  if (result) await load();
}
async function save() {
  const result = await command.send('notifications.preferences', {
    campus: session.selected,
    muted_topics: muted.value,
  });
  if (result) {
    session.dirty = false;
    success.value = 'Notification preferences saved for this campus.';
  }
}
async function reassign() {
  const row = data.data.value?.reassignable.find((r) => r.name === request.value);
  const result = await command.send('notifications.reassign_leave', {
    campus: session.selected,
    request: request.value,
    expected_revision: row?.revision,
    manager: manager.value,
    reason: reason.value,
  });
  if (result) {
    session.dirty = false;
    success.value = 'Leave review reassigned. The previous manager can no longer approve it.';
    await load();
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Your school inbox."
    description="Updates and approvals for your current campus, with links to the original records."
  />
  <NoticeBanner :message="command.error.value" kind="error" /><NoticeBanner
    :message="success"
    kind="success"
  />
  <RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
    ><template v-if="data.data.value">
      <section class="section-panel commerce-summary">
        <h2>Waiting for review</h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Task</th>
                <th>Status</th>
                <th>Created</th>
                <th>Next step</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="task in data.data.value.approvals" :key="task.kind + task.record">
                <td>
                  {{ task.kind }}<small>{{ task.record }}</small>
                </td>
                <td>
                  {{ task.expired ? 'Approval expired' : task.state
                  }}<small v-if="task.expires_at">Expires {{ task.expires_at }}</small>
                </td>
                <td>{{ task.created_at }}</td>
                <td><RouterLink :to="task.route">Open review</RouterLink></td>
              </tr>
              <tr v-if="!data.data.value.approvals.length">
                <td colspan="4" class="table-empty">No approvals waiting for your role.</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="form-help">
          The original module checks your current permission, approval limit and record revision
          when you act.
        </p>
      </section>
      <section class="section-panel commerce-summary">
        <h2>Recent updates</h2>
        <article v-for="notice in data.data.value.notices" :key="notice.name" class="notice-row">
          <h3>
            {{ notice.title }} <small>{{ notice.read ? 'Read' : 'Unread' }}</small>
          </h3>
          <p>{{ notice.body }}</p>
          <div class="footer-actions">
            <RouterLink :to="notice.route">Open record</RouterLink
            ><button
              v-if="!notice.read"
              class="button secondary"
              :disabled="command.busy.value"
              @click="read(notice)"
            >
              Mark read
            </button>
          </div>
        </article>
        <p v-if="!data.data.value.notices.length" class="form-help">You’re all caught up.</p>
      </section>
      <form
        v-if="data.data.value.reassignable.length"
        class="section-panel commerce-form homework-form"
        @submit.prevent="reassign"
        @input="session.dirty = true"
      >
        <h2>Reassign a pending leave review</h2>
        <label
          >Leave request<select v-model="request" required>
            <option value="">Choose pending leave</option>
            <option v-for="row in data.data.value.reassignable" :key="row.name" :value="row.name">
              {{ row.employee }} · {{ row.name }} · {{ row.manager }}
            </option>
          </select></label
        ><label
          >New manager<select v-model="manager" required>
            <option value="">Choose manager</option>
            <option v-for="person in data.data.value.managers" :key="person">{{ person }}</option>
          </select></label
        ><label>Reason<input v-model="reason" minlength="5" maxlength="500" required /></label
        ><button class="button primary" :disabled="command.busy.value">Reassign review</button>
      </form>
      <form
        class="section-panel commerce-form homework-form"
        @submit.prevent="save"
        @input="session.dirty = true"
      >
        <h2>Notification preferences</h2>
        <fieldset class="month-picker">
          <legend>Mute future optional in-app updates</legend>
          <label v-for="topic in topics" :key="topic.value"
            ><input v-model="muted" type="checkbox" :value="topic.value" />{{ topic.label }}</label
          >
        </fieldset>
        <p class="form-help">
          Approval tasks and document follow-ups remain available. Muting updates does not delete
          school records or past notifications.
        </p>
        <button class="button primary" :disabled="command.busy.value">Save preferences</button>
        <p
          v-for="(state, channel) in data.data.value.external_channels"
          :key="channel"
          class="form-help"
        >
          {{ channel }} · {{ state }}
        </p>
        <p class="form-help">
          Delivery is in-app only. External messaging requires a configured provider and verified
          destinations.
        </p>
      </form>
    </template></RequestState
  >
</template>

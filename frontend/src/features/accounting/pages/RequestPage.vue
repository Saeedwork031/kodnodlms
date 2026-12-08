<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { RouterLink, useRoute } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { RequestDetail } from '../types';
const session = useSession(),
  data = useResource<RequestDetail>(),
  route = useRoute(),
  command = useCommand();
const reason = ref(''),
  decision = ref('Approve');
const canDecide = computed(
  () =>
    session.campus?.roles.some((r) => ['Owner', 'Principal'].includes(r)) &&
    data.data.value?.requested_by !== session.state.user,
);
async function load() {
  await data.load('accounting.detail', {
    campus: session.selected,
    request: String(route.params.request),
  });
}
async function decide() {
  const result = await command.send('accounting.decide', {
    campus: session.selected,
    request: String(route.params.request),
    revision: data.data.value?.revision,
    decision: decision.value,
    reason: reason.value,
  });
  if (result) {
    session.dirty = false;
    await load();
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Review an accounting request."
    description="Check the source, amount and posting date before approving."
    ><RouterLink to="/accounting" class="button secondary">All requests</RouterLink></PageHeading
  >
  <RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
    ><template v-if="data.data.value"
      ><section class="section-panel commerce-summary">
        <p class="eyebrow">{{ data.data.value.kind }} · {{ data.data.value.state }}</p>
        <h2>{{ money(data.data.value.amount) }}</h2>
        <dl class="detail-grid">
          <dt>Source reference</dt>
          <dd>{{ data.data.value.entry.source_reference }}</dd>
          <dt>Reason</dt>
          <dd>{{ data.data.value.entry.reason }}</dd>
          <dt>Posting date</dt>
          <dd>{{ data.data.value.entry.posting_date }}</dd>
          <dt>Student</dt>
          <dd>{{ data.data.value.entry.student || 'Not applicable' }}</dd>
          <dt>Source record</dt>
          <dd>{{ data.data.value.entry.source_document || 'Not applicable' }}</dd>
          <dt>Expense account</dt>
          <dd>{{ data.data.value.entry.account || 'Not applicable' }}</dd>
          <dt>Paid from</dt>
          <dd>
            {{ data.data.value.entry.method }} · {{ data.data.value.entry.payment_reference }}
          </dd>
          <dt>Requested by</dt>
          <dd>{{ data.data.value.requested_by }}</dd>
          <dt>Approval expires</dt>
          <dd>{{ data.data.value.expires_at }}</dd>
          <dt>Posted document</dt>
          <dd>
            {{ data.data.value.document_type }} {{ data.data.value.document_name || 'Not posted' }}
          </dd>
        </dl>
        <div v-if="data.data.value.entry.lines.length" class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Account</th>
                <th>Debit</th>
                <th>Credit</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(line, i) in data.data.value.entry.lines" :key="i">
                <td>{{ line.account }}</td>
                <td>{{ money(line.debit) }}</td>
                <td>{{ money(line.credit) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-if="data.data.value.approved_by">
          Decision by {{ data.data.value.approved_by }} · {{ data.data.value.decision_reason }}
        </p>
      </section>
      <form
        v-if="data.data.value.state === 'Pending' && canDecide"
        class="section-panel commerce-form homework-form"
        @submit.prevent="decide"
        @input="session.dirty = true"
      >
        <h2>Independent review</h2>
        <NoticeBanner :message="command.error.value" kind="error" /><label
          >Decision<select v-model="decision">
            <option>Approve</option>
            <option>Reject</option>
          </select></label
        ><label
          >Review reason<textarea v-model="reason" minlength="5" maxlength="500" required /></label
        ><button class="button primary" :disabled="command.busy.value">
          {{ decision === 'Approve' ? 'Approve and post' : 'Reject request' }}
        </button>
      </form>
      <p v-else-if="data.data.value.state === 'Pending'" class="form-help">
        An independent principal or owner must review this request within their approval limit.
      </p>
    </template></RequestState
  >
</template>

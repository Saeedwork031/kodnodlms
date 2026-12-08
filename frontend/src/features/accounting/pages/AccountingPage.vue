<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import AccountingPolicy from '../components/AccountingPolicy.vue';
import EntryForm from '../components/EntryForm.vue';
import AdvanceAllocation from '../components/AdvanceAllocation.vue';
import type { AccountingWorkspace } from '../types';
const session = useSession(),
  data = useResource<AccountingWorkspace>(),
  mode = ref('');
async function load() {
  await data.load('accounting.workspace', { campus: session.selected });
}
async function saved() {
  mode.value = '';
  await load();
}
function open(value: string) {
  if (session.dirty && !window.confirm('Discard your unsaved accounting form?')) return;
  session.dirty = false;
  mode.value = mode.value === value ? '' : value;
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Every entry, reviewed and traceable."
    description="Student advances, refunds, expenses and opening balances, with independent approval."
    ><RouterLink to="/fees" class="button secondary">Student fees</RouterLink></PageHeading
  >
  <RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
    ><template v-if="data.data.value"
      ><div class="finance-summary">
        <div>
          <p class="eyebrow">{{ data.data.value.company }}</p>
          <strong>{{
            data.data.value.policy
              ? `Approval policy v${data.data.value.policy.version}`
              : 'Approval policy needed'
          }}</strong
          ><small>Every request needs another authorized reviewer.</small>
        </div>
        <div class="footer-actions">
          <button
            v-if="data.data.value.can_configure"
            class="button secondary"
            @click="open('policy')"
          >
            Approval policy</button
          ><button class="button secondary" @click="open('allocate')">Apply advance</button
          ><button
            class="button primary"
            :disabled="!data.data.value.policy"
            @click="open('entry')"
          >
            New request
          </button>
        </div>
      </div>
      <AccountingPolicy
        v-if="mode === 'policy'"
        :workspace="data.data.value"
        @saved="saved"
      /><EntryForm v-if="mode === 'entry'" :workspace="data.data.value" /><AdvanceAllocation
        v-if="mode === 'allocate'"
        :workspace="data.data.value"
      />
      <section class="section-panel commerce-summary">
        <h2>Requests and posted entries</h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Entry</th>
                <th>Reference</th>
                <th>Amount</th>
                <th>Status</th>
                <th>Requested by</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="request in data.data.value.requests" :key="request.name">
                <td>
                  <RouterLink :to="'/accounting/' + request.name">{{ request.kind }}</RouterLink
                  ><small>{{ request.document_name }}</small>
                </td>
                <td>{{ request.source_reference }}</td>
                <td>{{ money(request.amount) }}</td>
                <td>{{ request.state }}</td>
                <td>{{ request.requested_by }}</td>
              </tr>
              <tr v-if="!data.data.value.requests.length">
                <td colspan="5" class="table-empty">No accounting requests yet.</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="form-help">
          Most recent 100 requests. Full company balances and cash movements are available in
          Reports.
        </p>
      </section>
    </template></RequestState
  >
</template>

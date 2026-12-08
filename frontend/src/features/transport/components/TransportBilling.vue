<script setup lang="ts">
import { computed, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { money, schoolToday } from '@/shared/formatters';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { BillingPreview, TransportWorkspace } from '../types';
const props = defineProps<{ workspace: TransportWorkspace }>(),
  emit = defineEmits<{ saved: [] }>();
const session = useSession(),
  data = useResource<BillingPreview>(),
  command = useCommand(),
  period = ref(schoolToday(session.campus?.timezone).slice(0, 7)),
  account = ref(''),
  reason = ref(''),
  success = ref('');
const canPost = computed(() =>
  props.workspace.roles.some((r) => ['Owner', 'Principal', 'Accountant'].includes(r)),
);
const canConfigure = computed(() =>
  props.workspace.roles.some((r) => ['Owner', 'Principal'].includes(r)),
);
async function configure() {
  if (
    await command.send('transport.configure', {
      campus: session.selected,
      income_account: account.value,
    })
  )
    emit('saved');
}
async function load() {
  await data.load('transport.billing_preview', { campus: session.selected, period: period.value });
}
async function post() {
  if (
    await command.send('transport.post_billing', {
      campus: session.selected,
      period: data.data.value?.period,
      preview_fingerprint: data.data.value?.fingerprint,
    })
  ) {
    success.value = 'Transport invoices posted with their approved fare snapshots.';
    await load();
    emit('saved');
  }
}
async function reverse(bill: string) {
  if (
    await command.send('transport.reverse_billing', {
      campus: session.selected,
      bill,
      reason: reason.value,
    })
  ) {
    reason.value = '';
    emit('saved');
    await load();
  }
}
</script>
<template>
  <section class="section-panel commerce-form homework-form">
    <h2>Student transport billing</h2>
    <NoticeBanner :message="command.error.value" kind="error" /><NoticeBanner :message="success" />
    <template v-if="!workspace.settings"
      ><form v-if="canConfigure" class="homework-form" @submit.prevent="configure">
        <label
          >Transport income account<select v-model="account" required>
            <option value="">Choose the approved account</option>
            <option v-for="a in workspace.income_accounts" :key="a">{{ a }}</option>
          </select></label
        ><button class="button secondary" :disabled="command.busy.value">
          Approve billing account
        </button>
      </form>
      <p v-else>An owner or principal must approve the transport income account.</p></template
    >
    <template v-else
      ><form class="form-actions" @submit.prevent="load">
        <label>Billing month<input v-model="period" type="month" required /></label
        ><button class="button secondary" :disabled="data.loading.value">
          Review transport charges
        </button>
      </form>
      <RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
        ><template v-if="data.data.value"
          ><p>
            {{ data.data.value.period }} · {{ data.data.value.rows.length }} students ·
            <strong>{{ money(data.data.value.total) }}</strong>
          </p>
          <article v-for="r in data.data.value.rows" :key="r.student" class="contract-entry">
            <strong>{{ r.student_name }} · {{ money(r.total) }}</strong>
            <p class="form-help" v-for="s in r.sources" :key="s.assignment + s.fare">
              {{ s.from_date }} to {{ s.to_date }} · {{ s.eligible_days }}/{{ s.denominator }}
              {{ s.proration.toLowerCase() }} · {{ money(s.rate) }} monthly fare →
              {{ money(s.amount) }}
            </p>
          </article>
          <p v-if="!data.data.value.rows.length">
            No unbilled student transport charges remain for this month.
          </p>
          <button
            v-else-if="canPost"
            class="button primary"
            :disabled="command.busy.value || period !== data.data.value.period"
            @click="post"
          >
            Post transport invoices
          </button></template
        ></RequestState
      >
      <h3>Posted charge history</h3>
      <label v-if="canPost && workspace.bills.length" class="correction-field"
        >Reversal reason<input v-model="reason" minlength="5" maxlength="500"
      /></label>
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Student / period</th>
              <th>Amount</th>
              <th>Invoice</th>
              <th>State</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="b in workspace.bills" :key="b.name">
              <td>
                {{ b.snapshot.student_name }}<small>{{ b.period }} · version {{ b.version }}</small>
              </td>
              <td>{{ money(b.snapshot.total) }}</td>
              <td>{{ b.invoice }}</td>
              <td>{{ b.state }}</td>
              <td>
                <button
                  v-if="canPost && b.state === 'Posted'"
                  class="button quiet"
                  :disabled="command.busy.value || reason.length < 5"
                  @click="reverse(b.name)"
                >
                  Reverse invoice
                </button>
              </td>
            </tr>
            <tr v-if="!workspace.bills.length">
              <td colspan="5" class="table-empty">No transport invoices posted.</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
    <p class="form-help">
      Employee fares flow into the approved payroll preview. Student invoices appear in Fees &
      accounts and authorized family portals.
    </p>
  </section>
</template>

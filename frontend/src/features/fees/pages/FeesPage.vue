<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { ArrowDownLeft, Plus, Search, SlidersHorizontal } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { command, newKey } from '@/shared/api/client';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import ChargeForm from '../components/ChargeForm.vue';
import ReceiptForm from '../components/ReceiptForm.vue';
import type { FinanceWorkspace, Invoice } from '../types';
const session = useSession();
const workspace = useResource<FinanceWorkspace>();
const mode = ref<'invoice' | 'payment' | ''>('');
const tab = ref('invoices');
const search = ref('');
const success = ref('');
const error = ref('');
const busy = ref(false);
const initialInvoice = ref<Invoice>();
const setup = reactive({
  company_name: `${session.campus?.school_name || 'School'} Demo Accounts`,
  abbreviation: 'CDA',
  idempotency_key: newKey(),
});
const invoices = computed(
  () =>
    workspace.data.value?.invoices.filter((i) =>
      `${i.name} ${i.customer_name}`.toLowerCase().includes(search.value.toLowerCase()),
    ) || [],
);
const receipts = computed(
  () =>
    workspace.data.value?.receipts.filter((i) =>
      `${i.name} ${i.party_name}`.toLowerCase().includes(search.value.toLowerCase()),
    ) || [],
);
async function load() {
  await workspace.load('fees.workspace', { campus: session.selected });
}
async function configure() {
  busy.value = true;
  error.value = '';
  try {
    await command('fees.demo_setup', { ...setup, campus: session.selected });
    await load();
    success.value = 'Your demo accounts are ready. All postings stay in this isolated demo school.';
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not set up accounts.';
  } finally {
    busy.value = false;
  }
}
async function saved(message: string) {
  mode.value = '';
  success.value = message;
  await load();
}
function collect(invoice?: Invoice) {
  initialInvoice.value = invoice;
  mode.value = 'payment';
  success.value = '';
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Fees, without the loose ends."
    description="Clear balances. Confirmed payments. One student at a time."
    ><div v-if="workspace.data.value?.configured" class="footer-actions">
      <button
        v-if="workspace.data.value.can_post"
        class="button secondary"
        @click="mode = mode === 'invoice' ? '' : 'invoice'"
      >
        <Plus :size="16" />New fee</button
      ><button class="button primary" @click="collect()">
        <ArrowDownLeft :size="17" />Collect fee
      </button>
    </div></PageHeading
  ><NoticeBanner :message="success" kind="success" /><NoticeBanner
    :message="error"
    kind="error"
  /><RequestState :loading="workspace.loading.value" :error="workspace.error.value" @retry="load"
    ><template v-if="workspace.data.value"
      ><p v-if="session.campus?.roles.includes('Owner')">
        <RouterLink to="/fees/setup">Configure company and account mappings</RouterLink>
      </p>
      <section v-if="!workspace.data.value.configured" class="inline-form">
        <p class="eyebrow">A GOOD FOUNDATION FOR YOUR ACCOUNTS</p>
        <h2>Connect your school’s accounts</h2>
        <p class="page-description">
          Fees are enabled after the legal company and account mappings are configured.
        </p>
        <form
          v-if="session.campus?.is_demo && session.campus.roles.includes('Owner')"
          @submit.prevent="configure"
        >
          <div class="form-grid">
            <label
              >Demo company name<input
                v-model="setup.company_name"
                required
                maxlength="80" /></label
            ><label
              >Company code<input
                v-model="setup.abbreviation"
                required
                pattern="[A-Z0-9]{2,8}"
                maxlength="8"
            /></label>
          </div>
          <button class="button primary" :disabled="busy">
            {{ busy ? 'Setting up accounts…' : 'Set up demo accounts' }}
          </button>
          <p class="form-help">
            Creates a separate PKR chart of accounts inside your demo site. No payment provider or
            bank connection is used.
          </p>
        </form>
        <p v-else class="form-help">
          Ask your school owner to complete the accounting configuration.
        </p>
      </section>
      <template v-else
        ><div class="finance-summary">
          <div>
            <p class="eyebrow">TOTAL OUTSTANDING</p>
            <strong>{{ money(workspace.data.value.outstanding) }}</strong
            ><small>All posted invoices · {{ workspace.data.value.company }}</small>
          </div>
          <RouterLink
            v-if="workspace.data.value.can_post"
            class="button secondary"
            to="/fees/policies"
            ><SlidersHorizontal :size="16" />Fee policies & billing</RouterLink
          >
        </div>
        <ChargeForm
          v-if="mode === 'invoice'"
          :students="workspace.data.value.students"
          @saved="saved"
          @close="mode = ''"
        /><ReceiptForm
          v-if="mode === 'payment'"
          :key="initialInvoice?.name || 'new'"
          :students="workspace.data.value.students"
          :invoices="workspace.data.value.invoices"
          :initial-invoice="initialInvoice"
          @saved="saved"
          @close="mode = ''"
        />
        <div class="list-toolbar">
          <div class="tabs" role="tablist" aria-label="Fee records">
            <button
              role="tab"
              :aria-selected="tab === 'invoices'"
              :class="{ active: tab === 'invoices' }"
              @click="tab = 'invoices'"
            >
              Student fees</button
            ><button
              role="tab"
              :aria-selected="tab === 'receipts'"
              :class="{ active: tab === 'receipts' }"
              @click="tab = 'receipts'"
            >
              Receipts
            </button>
          </div>
          <label class="search-input"
            ><Search :size="17" /><input
              v-model="search"
              aria-label="Search fee records"
              placeholder="Find a student or reference…"
          /></label>
        </div>
        <div class="data-table-wrap">
          <table v-if="tab === 'invoices'" class="data-table">
            <thead>
              <tr>
                <th>Student / reference</th>
                <th>Due date</th>
                <th class="numeric">Amount</th>
                <th class="numeric">Still due</th>
                <th>Status</th>
                <th><span class="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="i in invoices" :key="i.name">
                <td>
                  <strong>{{ i.customer_name }}</strong
                  ><small>{{ i.name }}</small>
                </td>
                <td>{{ i.due_date }}</td>
                <td class="numeric">{{ money(i.grand_total) }}</td>
                <td class="numeric">
                  <strong>{{ money(i.outstanding_amount) }}</strong>
                </td>
                <td>
                  <span :class="['badge', i.outstanding_amount > 0 ? 'pending' : 'success']">{{
                    i.docstatus === 2 ? 'Cancelled' : i.status
                  }}</span>
                </td>
                <td>
                  <button
                    v-if="i.docstatus === 1 && i.outstanding_amount > 0"
                    class="text-link"
                    @click="collect(i)"
                  >
                    Collect
                  </button>
                </td>
              </tr>
              <tr v-if="!invoices.length">
                <td colspan="6" class="table-empty">
                  No fees in this view. Create a fee or run a reviewed billing batch.
                </td>
              </tr>
            </tbody>
          </table>
          <table v-else class="data-table">
            <thead>
              <tr>
                <th>Student / receipt</th>
                <th>Received on</th>
                <th class="numeric">Received</th>
                <th class="numeric">In advance</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in receipts" :key="r.name">
                <td>
                  <strong>{{ r.party_name }}</strong
                  ><small>{{ r.name }}</small>
                </td>
                <td>{{ r.posting_date }}</td>
                <td class="numeric">{{ money(r.paid_amount) }}</td>
                <td class="numeric">{{ money(r.unallocated_amount) }}</td>
              </tr>
              <tr v-if="!receipts.length">
                <td colspan="4" class="table-empty">
                  No receipts yet. Confirmed payments will appear here.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="form-help">
          Showing the latest 100 records. Cancelled documents remain in history. Credits are not
          cash collections.
        </p></template
      ></template
    ></RequestState
  >
</template>

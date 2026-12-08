<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useRoute, RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import PurchaseActions from '../components/PurchaseActions.vue';
import type { PurchaseDetail } from '../types';
const session = useSession(),
  route = useRoute(),
  data = useResource<PurchaseDetail>(),
  notice = ref('');
async function load() {
  await data.load('purchasing.detail', { campus: session.selected, request: route.params.request });
}
async function saved(message: string) {
  notice.value = message;
  await load();
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="A purchase, from start to finish."
    :description="
      data.data.value?.reason ||
      'Review the request and its receiving, billing and payment history.'
    "
    ><RouterLink class="button secondary" to="/purchasing">All purchases</RouterLink></PageHeading
  ><NoticeBanner :message="notice" kind="success" /><RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value"
      ><div class="list-toolbar">
        <strong>{{ data.data.value.state }}</strong
        ><span>{{ data.data.value.order || 'Order created after approval' }}</span>
      </div>
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Requested item</th>
              <th>Quantity</th>
              <th>Unit cost</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in data.data.value.requested_rows" :key="r.item">
              <td>{{ r.title }}</td>
              <td>{{ r.quantity }}</td>
              <td>{{ money(r.unit_cost) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <PurchaseActions :purchase="data.data.value" @saved="saved" />
      <h2 class="subsection-heading">Received and invoiced quantities</h2>
      <section
        v-for="receipt in data.data.value.receipts"
        :key="receipt.name"
        class="section-panel commerce-summary"
      >
        <h3>{{ receipt.name }}</h3>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Component</th>
                <th>Received</th>
                <th>Returned</th>
                <th>Invoiced</th>
                <th>Unbilled</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in receipt.rows" :key="r.source_line">
                <td>{{ r.title }}</td>
                <td>{{ r.received }}</td>
                <td>{{ r.returned }}</td>
                <td>{{ r.billed }}</td>
                <td>{{ r.available }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
      <h2 class="subsection-heading">Supplier invoices</h2>
      <div v-for="invoice in data.data.value.invoices" :key="invoice.name" class="record-line">
        <div>
          <strong>{{ invoice.bill_no }}</strong
          ><small class="block-note">{{ invoice.name }}</small>
        </div>
        <div>
          {{ money(invoice.grand_total) }} invoiced<small class="block-note">{{
            invoice.docstatus === 2
              ? 'Cancelled'
              : invoice.outstanding_amount === 0
              ? 'Paid in full'
              : money(invoice.outstanding_amount) + ' remains due'
          }}</small>
        </div>
      </div>
      <h2 class="subsection-heading">Transaction history</h2>
      <p v-if="!data.data.value.events.length" class="empty-note">
        No receipts or payments have been posted.
      </p>
      <div v-for="e in data.data.value.events" :key="e.document_name" class="record-line">
        <div>
          <strong>{{ e.kind }} · {{ e.document_name }}</strong
          ><small class="block-note">{{ e.reason }}</small>
        </div>
        <span>{{ e.creation }}</span>
      </div></template
    ></RequestState
  >
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useRoute, RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import SaleActions from '../components/SaleActions.vue';
import type { SaleDetail } from '../types';
const session = useSession(),
  route = useRoute(),
  data = useResource<SaleDetail>(),
  notice = ref('');
async function load() {
  await data.load('sales.detail', { campus: session.selected, sale: route.params.sale });
}
async function saved(message: string) {
  notice.value = message;
  await load();
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Every item has a history."
    description="Original delivery, component returns and the student's available credit."
    ><RouterLink class="button secondary" to="/sales">All sales</RouterLink></PageHeading
  ><NoticeBanner :message="notice" kind="success" /><RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value"
      ><div class="section-panel commerce-summary">
        <div class="section-title-row">
          <h2>{{ money(data.data.value.amount) }} original sale</h2>
          <strong>{{ data.data.value.invoice || 'Delivered · not yet invoiced' }}</strong>
        </div>
        <p>{{ data.data.value.delivery }}</p>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Component</th>
                <th>Delivered</th>
                <th>Returned</th>
                <th>Original unit price</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in data.data.value.rows" :key="r.source_line">
                <td>{{ r.title }}</td>
                <td>{{ r.quantity }}</td>
                <td>{{ r.returned }}</td>
                <td>{{ money(r.unit_price) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      <SaleActions :sale="data.data.value" @saved="saved" />
      <h2 class="subsection-heading">Returns and credit</h2>
      <p v-if="!data.data.value.credits.length" class="empty-note">
        No components have been returned.
      </p>
      <div v-for="c in data.data.value.credits" :key="c.name" class="record-line">
        <div>
          <strong>{{ c.credit_note }}</strong
          ><small class="block-note">{{ c.reason }} · {{ c.delivery_return }}</small>
        </div>
        <div>
          {{ money(c.amount) }} credit<small class="block-note"
            >{{ money(c.available) }} available</small
          >
        </div>
      </div></template
    ></RequestState
  >
</template>

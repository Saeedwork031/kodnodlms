<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import SaleForm from '../components/SaleForm.vue';
import type { SalesWorkspace } from '../types';
const session = useSession(),
  data = useResource<SalesWorkspace>(),
  adding = ref(false);
async function load() {
  await data.load('sales.workspace', { campus: session.selected });
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Supplies for every student."
    description="Deliver books and study packs, with a clear record of invoices and returns."
    ><button class="button primary" @click="adding = true">New sale / delivery</button></PageHeading
  ><RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value"
      ><SaleForm v-if="adding" :workspace="data.data.value" @cancel="adding = false" />
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Student</th>
              <th>Delivery</th>
              <th>Invoice</th>
              <th>Date</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="sale in data.data.value.sales" :key="sale.name">
              <td>
                <RouterLink :to="'/sales/' + sale.name"
                  ><strong>{{
                    data.data.value.students.find((s) => s.name === sale.student)?.student_name ||
                    sale.student
                  }}</strong></RouterLink
                >
              </td>
              <td>{{ sale.delivery_note }}</td>
              <td>{{ sale.invoice || 'Ready to invoice' }}</td>
              <td>{{ sale.creation }}</td>
            </tr>
            <tr v-if="!data.data.value.sales.length">
              <td colspan="4" class="table-empty">
                Deliver your first book or study pack when stock is available.
              </td>
            </tr>
          </tbody>
        </table>
      </div></template
    ></RequestState
  >
</template>

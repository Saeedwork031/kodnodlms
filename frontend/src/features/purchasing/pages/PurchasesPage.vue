<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import PurchaseForm from '../components/PurchaseForm.vue';
import UrgentPolicyForm from '../components/UrgentPolicyForm.vue';
import type { PurchaseWorkspace } from '../types';
const session = useSession(),
  data = useResource<PurchaseWorkspace>(),
  adding = ref(false);
async function load() {
  await data.load('purchasing.workspace', { campus: session.selected });
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Supplies, with a clear trail."
    description="Request, approve, receive and settle your school purchases."
    ><button v-if="data.data.value?.can_request" class="button primary" @click="adding = true">
      New purchase request
    </button></PageHeading
  ><RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value"
      ><PurchaseForm
        v-if="adding"
        :workspace="data.data.value"
        @saved="load"
        @cancel="adding = false"
      />
      <UrgentPolicyForm
        v-if="data.data.value.urgent_policy"
        :policy="data.data.value.urgent_policy"
        @saved="load"
      />
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Request</th>
              <th>Supplier</th>
              <th>Needed by</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in data.data.value.requests" :key="r.name">
              <td>
                <RouterLink :to="'/purchasing/' + r.name"
                  ><strong>{{ r.reason }}</strong></RouterLink
                ><small class="block-note">{{ r.purchase_order || 'Awaiting review' }}</small>
              </td>
              <td>
                {{
                  data.data.value.suppliers.find((s) => s.name === r.supplier)?.supplier_name ||
                  r.supplier
                }}
              </td>
              <td>{{ r.needed_on }}</td>
              <td>{{ r.urgent ? 'Urgent · ' : '' }}{{ r.state }}</td>
            </tr>
            <tr v-if="!data.data.value.requests.length">
              <td colspan="4" class="table-empty">Start with the supplies your school needs.</td>
            </tr>
          </tbody>
        </table>
      </div></template
    ></RequestState
  >
</template>

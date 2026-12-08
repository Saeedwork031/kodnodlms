<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { Package, ArrowRightLeft } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import WarehouseSetup from '../components/WarehouseSetup.vue';
import CatalogForm from '../components/CatalogForm.vue';
import MovementForm from '../components/MovementForm.vue';
import CountPanel from '../components/CountPanel.vue';
import ReorderForm from '../components/ReorderForm.vue';
import type { CatalogItem, InventoryWorkspace } from '../types';
const session = useSession();
const data = useResource<InventoryWorkspace>();
const mode = ref('');
const selectedItem = ref<CatalogItem>();
const success = ref('');
const query = ref('');
const catalogPage = ref(1);
async function load() {
  await data.load('inventory.workspace', {
    campus: session.selected,
    q: query.value,
    page: catalogPage.value,
  });
}
async function search(page = 1) {
  mode.value = '';
  catalogPage.value = page;
  await load();
}
async function saved() {
  mode.value = '';
  selectedItem.value = undefined;
  success.value = 'School stock records saved.';
  await load();
}
function edit(item?: CatalogItem) {
  selectedItem.value = item;
  mode.value = 'catalog';
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Every book, in its place."
    description="Keep school supplies accounted for, from the store to the classroom."
    ><RouterLink class="button secondary" to="/study-packs"
      ><Package :size="16" />Study packs</RouterLink
    ></PageHeading
  ><NoticeBanner :message="success" kind="success" /><RequestState
    :loading="data.loading.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value"
      ><WarehouseSetup
        v-if="!data.data.value.warehouse && data.data.value.can_configure"
        :accounts="data.data.value.accounts"
        @saved="saved"
      />
      <p v-else-if="!data.data.value.warehouse" class="empty-note">
        Your school owner needs to configure this campus’s store.
      </p>
      <template v-else
        ><div class="list-toolbar">
          <div>
            <p class="eyebrow">CAMPUS STORE</p>
            <strong>{{ data.data.value.warehouse }}</strong
            ><small class="block-note">{{ data.data.value.company }}</small>
          </div>
          <div class="form-actions">
            <button v-if="data.data.value.can_price" class="button secondary" @click="edit()">
              Add item</button
            ><button
              v-if="data.data.value.can_move"
              class="button primary"
              @click="mode = 'movement'"
            >
              <ArrowRightLeft :size="16" />Record movement</button
            ><button
              v-if="data.data.value.can_move"
              class="button secondary"
              :disabled="!data.data.value.count_available"
              @click="mode = 'count'"
            >
              Physical count
            </button>
          </div>
        </div>
        <form class="form-grid two" @submit.prevent="search()">
          <label
            >Find catalog item<input
              v-model="query"
              maxlength="100"
              placeholder="Item name or code"
          /></label>
          <div class="form-actions">
            <button class="button secondary" :disabled="data.loading.value">Search catalog</button
            ><button
              type="button"
              class="button quiet"
              @click="
                query = '';
                search();
              "
            >
              Clear filter
            </button>
          </div>
        </form>
        <p v-if="!data.data.value.count_available" class="form-help">
          Monthly counts require the complete, unfiltered catalog, with at most 500 items in this
          pilot. Catalog search, movements and purchasing remain available.
        </p>
        <CatalogForm
          v-if="mode === 'catalog'"
          :item="selectedItem"
          @saved="saved"
          @cancel="mode = ''"
        /><ReorderForm
          v-if="mode === 'reorder' && selectedItem"
          :key="selectedItem.item"
          :item="selectedItem"
          @saved="saved"
          @cancel="mode = ''"
        /><MovementForm
          v-if="mode === 'movement'"
          :items="data.data.value.items"
          :can-receive="data.data.value.can_price"
          @saved="saved"
          @cancel="mode = ''"
        /><CountPanel
          v-if="mode === 'count'"
          :items="data.data.value.items"
          :counts="data.data.value.counts"
          :can-approve="data.data.value.can_price"
          @saved="saved"
        />
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Item</th>
                <th>In store</th>
                <th>Stock value</th>
                <th>Selling price</th>
                <th>Reorder advice</th>
                <th><span class="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in data.data.value.items" :key="item.item">
                <td>
                  <strong>{{ item.title }}</strong
                  ><small class="block-note">{{ item.sku }}</small>
                </td>
                <td>{{ item.quantity }} units</td>
                <td>{{ money(item.stock_value) }}</td>
                <td>{{ money(item.selling_price) }}</td>
                <td>
                  <span v-if="!item.reorder" class="badge pending">Unconfigured</span>
                  <template v-else
                    ><strong>{{
                      item.reorder_needed
                        ? `Review purchase of ${item.suggested_quantity} units`
                        : 'Above reorder level'
                    }}</strong
                    ><small class="block-note"
                      >At {{ item.reorder.reorder_at }} · target
                      {{ item.reorder.target_quantity }} · version {{ item.reorder.version }}</small
                    ></template
                  >
                </td>
                <td>
                  <button
                    v-if="data.data.value.can_price"
                    class="button quiet"
                    :aria-label="`Change price for ${item.title}`"
                    @click="edit(item)"
                  >
                    Change price
                  </button>
                  <button
                    v-if="data.data.value.can_configure"
                    class="button quiet"
                    :aria-label="`Reorder policy for ${item.title}`"
                    @click="
                      selectedItem = item;
                      mode = 'reorder';
                    "
                  >
                    Reorder policy
                  </button>
                </td>
              </tr>
              <tr v-if="!data.data.value.items.length">
                <td colspan="6" class="table-empty">
                  Add approved catalog items, then receive your opening stock.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="form-actions">
          <button
            class="button secondary"
            :disabled="catalogPage === 1"
            @click="search(catalogPage - 1)"
          >
            Previous items</button
          ><span>Catalog page {{ catalogPage }} · up to 500 items per page</span
          ><button
            class="button secondary"
            :disabled="!data.data.value.catalog_has_more"
            @click="search(catalogPage + 1)"
          >
            Next items
          </button>
        </div>
        <h2 class="subsection-heading">Stock history</h2>
        <p class="form-help">
          Receipts, deliveries, returns and adjustments from this warehouse’s stock ledger. Latest
          100 entries.
        </p>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Item</th>
                <th>Source</th>
                <th>Quantity change</th>
                <th>Value change</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="entry in data.data.value.ledger" :key="entry.name">
                <td>
                  {{
                    data.data.value.items.find((i) => i.item === entry.item_code)?.title ||
                    entry.item_code
                  }}
                </td>
                <td>
                  {{ entry.voucher_type
                  }}<small class="block-note"
                    >{{ entry.voucher_no }} · {{ entry.posting_date }}</small
                  >
                </td>
                <td>{{ entry.actual_qty > 0 ? '+' : '' }}{{ entry.actual_qty }}</td>
                <td>{{ money(entry.stock_value_difference) }}</td>
              </tr>
              <tr v-if="!data.data.value.ledger.length">
                <td colspan="4" class="table-empty">Posted stock transactions will appear here.</td>
              </tr>
            </tbody>
          </table>
        </div>
        <h2 class="subsection-heading">Manual movements and transfers</h2>
        <div v-if="!data.data.value.movements.length" class="empty-note">
          No manual movements or campus transfers have been recorded.
        </div>
        <div v-for="move in data.data.value.movements" :key="move.name" class="record-line">
          <div>
            <strong>{{ move.kind }}</strong
            ><small class="block-note">{{ move.reason }}</small>
          </div>
          <div>
            {{ move.stock_entry }}<small class="block-note">{{ move.creation }}</small>
          </div>
        </div></template
      ></template
    ></RequestState
  >
</template>

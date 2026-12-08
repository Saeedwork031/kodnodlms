<script setup lang="ts">
import { reactive } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { CatalogItem } from '../types';
const props = defineProps<{ item?: CatalogItem }>();
const emit = defineEmits<{ saved: []; cancel: [] }>();
const session = useSession();
const command = useCommand();
const form = reactive({
  sku: props.item?.sku || '',
  title: props.item?.title || '',
  selling_price: String(props.item?.selling_price || ''),
  reason: '',
});
async function save() {
  const payload = props.item
    ? {
        campus: session.selected,
        catalog_item: props.item.name,
        expected_revision: props.item.revision,
        selling_price: form.selling_price,
        reason: form.reason,
      }
    : {
        campus: session.selected,
        sku: form.sku,
        title: form.title,
        selling_price: form.selling_price,
      };
  if (await command.send(props.item ? 'inventory.price' : 'inventory.item', payload)) {
    session.dirty = false;
    emit('saved');
  }
}
</script>
<template>
  <form class="section-panel homework-form" @submit.prevent="save" @input="session.dirty = true">
    <div class="section-title-row">
      <h2>{{ item ? 'Approve a price change' : 'Add a stock item' }}</h2>
      <button class="button quiet" type="button" @click="emit('cancel')">Close</button>
    </div>
    <NoticeBanner :message="command.error.value" kind="error" />
    <p v-if="item">{{ item.title }} · {{ item.sku }}</p>
    <template v-else
      ><label
        >Item code<input
          v-model="form.sku"
          pattern="[A-Za-z0-9][A-Za-z0-9_-]{1,39}"
          required
          placeholder="BOOK-A" /></label
      ><label
        >Item name<input
          v-model="form.title"
          required
          maxlength="100"
          placeholder="Mathematics book" /></label></template
    ><label
      >Approved selling price · PKR<input
        v-model="form.selling_price"
        type="number"
        min="0.01"
        step="0.01"
        max="10000000"
        required /></label
    ><label v-if="item"
      >Reason for this change<textarea
        v-model="form.reason"
        minlength="5"
        maxlength="500"
        required
      />
    </label>
    <p class="form-help">
      The catalog is shared by campuses in the same company. Approved prices apply to future
      transactions; existing pack versions and invoices retain their prices.
    </p>
    <button class="button primary" :disabled="command.busy.value">
      {{ item ? 'Approve price' : 'Save approved item' }}
    </button>
  </form>
</template>

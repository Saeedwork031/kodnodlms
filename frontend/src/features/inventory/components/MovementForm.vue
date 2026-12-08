<script setup lang="ts">
import RecordSelect from '@/shared/ui/RecordSelect.vue';
import { computed, reactive } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { CatalogItem } from '../types';
defineProps<{ items: CatalogItem[]; canReceive: boolean }>();
const emit = defineEmits<{ saved: []; cancel: [] }>();
const session = useSession();
const command = useCommand();
const form = reactive({
  kind: 'Material Issue',
  target_campus: '',
  reason: '',
  lines: [{ item: '', quantity: 1, unit_cost: '' }],
});
const destinations = computed(() =>
  session.state.campuses.filter(
    (c) =>
      c.name !== session.selected &&
      c.roles.some((r) => ['Owner', 'Principal', 'Inventory', 'Accountant'].includes(r)),
  ),
);
async function save() {
  const result = await command.send('inventory.move', {
    campus: session.selected,
    kind: form.kind,
    target_campus: form.kind === 'Material Transfer' ? form.target_campus : null,
    reason: form.reason,
    lines: form.lines.map((r) => ({
      item: r.item,
      quantity: Number(r.quantity),
      unit_cost: form.kind === 'Material Receipt' ? r.unit_cost : null,
    })),
  });
  if (result) {
    session.dirty = false;
    emit('saved');
  }
}
</script>
<template>
  <form class="section-panel homework-form" @submit.prevent="save" @input="session.dirty = true">
    <div class="section-title-row">
      <h2>Record a stock movement</h2>
      <button class="button quiet" type="button" @click="emit('cancel')">Close</button>
    </div>
    <NoticeBanner :message="command.error.value" kind="error" /><label
      >Movement<select v-model="form.kind">
        <option>Material Issue</option>
        <option>Material Transfer</option>
        <option v-if="canReceive">Material Receipt</option>
      </select></label
    >
    <p class="form-help">
      Use direct receipts for approved opening stock or adjustments. Supplier deliveries belong to
      purchasing.
    </p>
    <label v-if="form.kind === 'Material Transfer'"
      >Destination campus<select v-model="form.target_campus" required>
        <option value="">Choose authorized campus</option>
        <option v-for="c in destinations" :key="c.name" :value="c.name">
          {{ c.campus_name }}
        </option></select
      ><small>Both campuses must use the same legal company.</small></label
    >
    <div v-for="(row, index) in form.lines" :key="index" class="stock-line-form">
      <RecordSelect v-model="row.item" label="Item" kind="Item" purpose="inventory" /><label
        >Quantity<input
          v-model="row.quantity"
          type="number"
          min="1"
          max="10000"
          step="1"
          required /></label
      ><label v-if="form.kind === 'Material Receipt'"
        >Unit cost · PKR<input
          v-model="row.unit_cost"
          type="number"
          min="0.01"
          step="0.01"
          required /></label
      ><button
        v-if="form.lines.length > 1"
        type="button"
        class="button quiet"
        :aria-label="`Remove stock line ${index + 1}`"
        @click="form.lines.splice(index, 1)"
      >
        Remove
      </button>
    </div>
    <button
      type="button"
      class="button secondary"
      @click="form.lines.push({ item: '', quantity: 1, unit_cost: '' })"
    >
      Add item</button
    ><label
      >Reason or source reference<textarea
        v-model="form.reason"
        required
        minlength="5"
        maxlength="500"
        rows="2"
      /></label
    ><button class="button primary" :disabled="command.busy.value">Post stock movement</button>
  </form>
</template>

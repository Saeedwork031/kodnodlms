<script setup lang="ts">
import { ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { CatalogItem, StockCount } from '../types';
const props = defineProps<{ items: CatalogItem[]; counts: StockCount[]; canApprove: boolean }>();
const emit = defineEmits<{ saved: [] }>();
const session = useSession();
const command = useCommand();
const editing = ref(false);
const revision = ref(0);
const reason = ref('');
const reviewReason = ref('');
const rows = ref<{ item: string; title: string; counted_quantity: number | null }[]>([]);
function open(count?: StockCount) {
  revision.value = count?.revision || 0;
  reason.value = '';
  rows.value = props.items.map((i) => ({ item: i.item, title: i.title, counted_quantity: null }));
  editing.value = true;
}
async function save() {
  if (
    await command.send('inventory.count', {
      campus: session.selected,
      expected_revision: revision.value,
      reason: reason.value,
      rows: rows.value.map((r) => ({ item: r.item, counted_quantity: r.counted_quantity })),
    })
  ) {
    session.dirty = false;
    editing.value = false;
    emit('saved');
  }
}
async function review(count: StockCount, action: string) {
  if (
    await command.send('inventory.review_count', {
      campus: session.selected,
      count: count.name,
      expected_revision: count.revision,
      action,
      reason: reviewReason.value,
    })
  ) {
    reviewReason.value = '';
    emit('saved');
  }
}
</script>
<template>
  <section class="section-panel homework-form">
    <div class="section-title-row">
      <h2>Monthly physical count</h2>
      <button class="button secondary" :disabled="!items.length" @click="open()">
        Start count
      </button>
    </div>
    <p class="form-help">
      Enter actual counted quantities. A different authorized person approves the count on the same
      day. Any intervening stock movement requires a recount.
    </p>
    <NoticeBanner :message="command.error.value" kind="error" />
    <form v-if="editing" @submit.prevent="save" @input="session.dirty = true">
      <div v-for="row in rows" :key="row.item" class="marking-row">
        <label :for="`count-${row.item}`">{{ row.title }}</label
        ><input
          :id="`count-${row.item}`"
          v-model="row.counted_quantity"
          type="number"
          min="0"
          max="1000000"
          step="1"
          required
        />
      </div>
      <label>Count notes<textarea v-model="reason" minlength="5" maxlength="500" required /></label>
      <div class="form-actions">
        <button class="button primary" :disabled="command.busy.value">
          Submit count for approval
        </button>
      </div>
    </form>
    <label v-if="counts.some((c) => c.state === 'Pending') && canApprove"
      >Review reason<textarea v-model="reviewReason" minlength="5" maxlength="500" rows="2" />
    </label>
    <div v-for="count in counts" :key="count.name" class="count-review">
      <div>
        <strong>{{ count.period }} · {{ count.state }}</strong>
        <p>{{ count.reason }}</p>
        <small v-if="count.reconciliation">Adjustment {{ count.reconciliation }}</small>
      </div>
      <div class="form-actions">
        <button v-if="count.state === 'Rejected'" class="button secondary" @click="open(count)">
          Recount</button
        ><template
          v-if="count.state === 'Pending' && canApprove && count.counted_by !== session.state.user"
          ><button
            class="button secondary"
            :disabled="command.busy.value || reviewReason.trim().length < 5"
            @click="review(count, 'Reject')"
          >
            Reject</button
          ><button
            class="button primary"
            :disabled="command.busy.value || reviewReason.trim().length < 5"
            @click="review(count, 'Approve')"
          >
            Approve count
          </button></template
        >
      </div>
    </div>
  </section>
</template>

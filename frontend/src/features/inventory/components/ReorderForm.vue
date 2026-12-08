<script setup lang="ts">
import { reactive } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { CatalogItem } from '../types';
const props = defineProps<{ item: CatalogItem }>();
const emit = defineEmits<{ saved: []; cancel: [] }>();
const session = useSession(),
  command = useCommand();
const form = reactive({
  reorder_at: props.item.reorder?.reorder_at ?? 0,
  target_quantity: props.item.reorder?.target_quantity ?? 1,
  reason: '',
});
async function save() {
  const result = await command.send('inventory.approve_reorder', {
    campus: session.selected,
    item: props.item.item,
    expected_version: props.item.reorder?.version ?? 0,
    ...form,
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
      <h2>Approve reorder levels</h2>
      <button type="button" class="button quiet" @click="emit('cancel')">Close</button>
    </div>
    <p>{{ item.title }} · this campus store</p>
    <NoticeBanner :message="command.error.value" kind="error" />
    <label
      >Reorder at or below<input
        v-model.number="form.reorder_at"
        type="number"
        min="0"
        max="1000000"
        step="1"
        required
    /></label>
    <label
      >Target stock quantity<input
        v-model.number="form.target_quantity"
        type="number"
        :min="form.reorder_at + 1"
        max="1000000"
        step="1"
        required
    /></label>
    <label
      >Reorder approval reason<textarea
        v-model="form.reason"
        minlength="5"
        maxlength="500"
        required
      />
    </label>
    <p class="form-help">
      The suggestion uses stock currently in this store. Review open purchase orders before
      ordering. Approval records a new policy version; ordering remains a separate purchase request.
    </p>
    <button class="button primary" :disabled="command.busy.value">Approve reorder policy</button>
  </form>
</template>

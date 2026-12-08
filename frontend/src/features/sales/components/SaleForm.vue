<script setup lang="ts">
import RecordSelect from '@/shared/ui/RecordSelect.vue';
import { reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import { money } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { SalesWorkspace } from '../types';
const props = defineProps<{ workspace: SalesWorkspace }>();
const emit = defineEmits<{ cancel: [] }>();
const session = useSession(),
  router = useRouter(),
  command = useCommand();
const form = reactive({
  student: '',
  pack: '',
  pack_quantity: 1,
  invoice_now: props.workspace.can_invoice,
  reason: '',
});
const lines = ref<{ item: string; quantity: number }[]>([]);
async function save() {
  const result = await command.send<{ sale: string }>('sales.create', {
    campus: session.selected,
    ...form,
    pack: form.pack || null,
    lines: lines.value,
  });
  if (result) {
    session.dirty = false;
    await router.push('/sales/' + result.sale);
  }
}
</script>
<template>
  <form
    class="section-panel homework-form commerce-form"
    @submit.prevent="save"
    @input="session.dirty = true"
  >
    <div class="section-title-row">
      <h2>Deliver school supplies</h2>
      <button class="button quiet" type="button" @click="emit('cancel')">Close</button>
    </div>
    <NoticeBanner :message="command.error.value" kind="error" />
    <RecordSelect v-model="form.student" label="Student" kind="Student" purpose="sales" />
    <div class="form-grid">
      <label
        >Study pack (optional)<select v-model="form.pack">
          <option value="">Choose individual items</option>
          <option v-for="p in workspace.packs" :key="p.name" :value="p.name">
            {{ p.title }} · v{{ p.version }} · {{ money(p.selling_price) }}
          </option>
        </select></label
      ><label v-if="form.pack"
        >Sets<input v-model.number="form.pack_quantity" type="number" min="1" max="1000" required
      /></label>
    </div>
    <div v-for="(row, i) in lines" :key="i" class="stock-line">
      <RecordSelect v-model="row.item" label="Item" kind="Item" purpose="sales" /><label
        >Quantity<input
          v-model.number="row.quantity"
          type="number"
          min="1"
          max="1000"
          required /></label
      ><button
        class="button quiet"
        type="button"
        :aria-label="`Remove sale item ${i + 1}`"
        @click="lines.splice(i, 1)"
      >
        Remove
      </button>
    </div>
    <button class="button quiet" type="button" @click="lines.push({ item: '', quantity: 1 })">
      + Add an individual item
    </button>
    <label
      >Sale / delivery note<textarea
        v-model="form.reason"
        minlength="5"
        maxlength="500"
        required
      /></label
    ><label v-if="workspace.can_invoice" class="check-label"
      ><input v-model="form.invoice_now" type="checkbox" />Create the linked invoice now</label
    >
    <p class="form-help">
      Approved prices are retained with the delivery. A later invoice uses those same prices. Stock
      leaves the store once.
    </p>
    <button class="button primary" :disabled="command.busy.value">
      {{ form.invoice_now ? 'Post delivery and invoice' : 'Post delivery' }}
    </button>
  </form>
</template>

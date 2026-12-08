<script setup lang="ts">
import RecordSelect from '@/shared/ui/RecordSelect.vue';
import { reactive, ref, watch } from 'vue';
import { useRouter } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { PurchaseWorkspace } from '../types';
const props = defineProps<{ workspace: PurchaseWorkspace }>();
const emit = defineEmits<{ saved: []; cancel: [] }>();
const session = useSession(),
  router = useRouter(),
  command = useCommand();
const supplierName = ref('');
const form = reactive({
  urgent: false,
  supplier: '',
  needed_on: new Date().toLocaleDateString('en-CA'),
  reason: '',
  pack: '',
  pack_quantity: 1,
});
const lines = ref<{ item: string; quantity: number; unit_cost: string }[]>([
  { item: '', quantity: 1, unit_cost: '' },
]);
function usePack() {
  const p = props.workspace.packs.find((p) => p.name === form.pack);
  if (p) {
    const components = JSON.parse(p.components) as { item: string; quantity: number }[];
    lines.value = components.map((r) => ({
      item: r.item,
      quantity: r.quantity * form.pack_quantity,
      unit_cost: lines.value.find((previous) => previous.item === r.item)?.unit_cost || '',
    }));
  }
}
watch(() => [form.pack, form.pack_quantity], usePack);
async function addSupplier() {
  if (
    await command.send('purchasing.supplier', {
      campus: session.selected,
      title: supplierName.value,
    })
  ) {
    supplierName.value = '';
    session.dirty = false;
    emit('saved');
  }
}
async function save() {
  const result = await command.send<{ request: string }>('purchasing.request', {
    campus: session.selected,
    ...form,
    pack: form.pack || null,
    pack_quantity: form.pack ? form.pack_quantity : null,
    lines: lines.value,
  });
  if (result) {
    session.dirty = false;
    await router.push('/purchasing/' + result.request);
  }
}
</script>
<template>
  <div class="section-panel homework-form commerce-form">
    <div class="section-title-row">
      <h2>Request school supplies</h2>
      <button class="button quiet" @click="emit('cancel')">Close</button>
    </div>
    <NoticeBanner :message="command.error.value" kind="error" />
    <details v-if="workspace.can_supplier">
      <summary>Add a supplier</summary>
      <form class="form-actions" @submit.prevent="addSupplier">
        <label
          >Supplier name<input
            v-model="supplierName"
            required
            minlength="2"
            maxlength="100" /></label
        ><button class="button secondary" :disabled="command.busy.value">Save supplier</button>
      </form>
    </details>
    <form class="homework-form" @submit.prevent="save" @input="session.dirty = true">
      <div class="form-grid">
        <RecordSelect
          v-model="form.supplier"
          label="Supplier"
          kind="Supplier"
          purpose="purchasing"
        /><label>Needed by<input v-model="form.needed_on" type="date" required /></label>
      </div>
      <div class="form-grid">
        <label
          >Study pack (optional)<select v-model="form.pack" @change="usePack">
            <option value="">Choose individual items</option>
            <option v-for="p in workspace.packs" :key="p.name" :value="p.name">
              {{ p.title }} · v{{ p.version }}
            </option>
          </select></label
        ><label v-if="form.pack"
          >Number of sets<input
            v-model.number="form.pack_quantity"
            type="number"
            min="1"
            max="1000"
            @change="usePack"
        /></label>
      </div>
      <fieldset>
        <legend>Components and agreed purchase cost</legend>
        <div v-for="(row, i) in lines" :key="i" class="stock-line">
          <RecordSelect
            v-model="row.item"
            label="Item"
            kind="Item"
            purpose="purchasing"
            :disabled="!!form.pack"
          /><label
            >Quantity<input
              v-model.number="row.quantity"
              type="number"
              min="1"
              max="10000"
              required
              :readonly="!!form.pack" /></label
          ><label
            >Unit cost · PKR<input
              v-model="row.unit_cost"
              type="number"
              min="0.01"
              step="0.01"
              required /></label
          ><button
            v-if="!form.pack && lines.length > 1"
            class="button quiet"
            type="button"
            :aria-label="`Remove item ${i + 1}`"
            @click="lines.splice(i, 1)"
          >
            Remove
          </button>
        </div>
      </fieldset>
      <button
        v-if="!form.pack"
        class="button quiet"
        type="button"
        @click="lines.push({ item: '', quantity: 1, unit_cost: '' })"
      >
        + Add component
      </button>
      <label
        >Why these supplies are needed<textarea
          v-model="form.reason"
          :minlength="form.urgent ? 15 : 5"
          maxlength="500"
          required
        />
      </label>
      <label class="checkbox-label"
        ><input
          v-model="form.urgent"
          type="checkbox"
          :disabled="!workspace.urgent_policy?.current?.urgent_enabled"
        />Urgent review requested</label
      >
      <p class="form-help">
        Another owner or principal must approve before receiving stock.
        <template v-if="workspace.urgent_policy?.current?.urgent_enabled"
          >Urgent limit: PKR {{ workspace.urgent_policy.current.urgent_limit }}. Explain the urgency
          above.</template
        ><template v-else>The school has not enabled urgent purchasing.</template>
      </p>
      <button class="button primary" :disabled="command.busy.value">Submit for approval</button>
    </form>
  </div>
</template>

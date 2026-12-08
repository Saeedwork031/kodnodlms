<script setup lang="ts">
import RecordSelect from '@/shared/ui/RecordSelect.vue';
import { onMounted, reactive, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { Package, Plus } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { InventoryWorkspace } from '@/features/inventory';
interface Component {
  item: string;
  quantity: number;
  unit_selling_price: string;
  title?: string;
}
interface Pack {
  name: string;
  pack_code: string;
  title: string;
  version: number;
  selling_price: number;
  components: Component[];
}
const session = useSession();
const data = useResource<Pack[]>();
const inventory = useResource<InventoryWorkspace>();
const command = useCommand();
const editing = ref(false);
const success = ref('');
const form = reactive({
  pack_code: '',
  title: '',
  expected_version: 0,
  components: [{ item: '', quantity: 1, unit_selling_price: '' }] as Component[],
});
async function load() {
  await Promise.all([
    data.load('study_packs.workspace', { campus: session.selected }),
    inventory.load('inventory.workspace', { campus: session.selected }),
  ]);
}
function open(pack?: Pack) {
  form.pack_code = pack?.pack_code || '';
  form.title = pack?.title || '';
  form.expected_version = pack?.version || 0;
  form.components = pack
    ? pack.components.map((r) => ({
        item: r.item,
        quantity: r.quantity,
        unit_selling_price: String(r.unit_selling_price),
      }))
    : [{ item: '', quantity: 1, unit_selling_price: '' }];
  editing.value = true;
}
async function save() {
  const result = await command.send<{ version: number; selling_price: string }>(
    'study_packs.create',
    {
      campus: session.selected,
      ...form,
      components: form.components.map((r) => ({
        item: r.item,
        quantity: Number(r.quantity),
        unit_selling_price: r.unit_selling_price,
      })),
    },
  );
  if (result) {
    session.dirty = false;
    editing.value = false;
    success.value = `Version ${result.version} approved · ${money(result.selling_price)} per pack.`;
    await load();
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Ready for a new chapter."
    description="Build study packs from the books and supplies in your school catalog."
    ><RouterLink to="/inventory" class="button secondary">Back to stock</RouterLink
    ><button v-if="inventory.data.value?.can_price" class="button primary" @click="open()">
      <Plus :size="17" />Create study pack
    </button></PageHeading
  ><NoticeBanner :message="success" kind="success" /><NoticeBanner
    :message="command.error.value || inventory.error.value"
    kind="error"
  /><RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
    ><form
      v-if="editing"
      class="section-panel homework-form"
      @submit.prevent="save"
      @input="session.dirty = true"
    >
      <h2>{{ form.expected_version ? 'Approve a new pack version' : 'Create a study pack' }}</h2>
      <div class="form-grid">
        <label
          >Pack code<input
            v-model="form.pack_code"
            pattern="[A-Za-z0-9][A-Za-z0-9_-]{1,39}"
            required
            :readonly="!!form.expected_version"
            placeholder="GRADE-7" /></label
        ><label
          >Pack name<input
            v-model="form.title"
            required
            maxlength="100"
            placeholder="Grade 7 study pack"
        /></label>
      </div>
      <h3>Component values</h3>
      <p class="form-help">
        Assign each component its approved selling value. These values determine the pack price and
        the credit for an eligible component return. New versions preserve earlier transactions.
      </p>
      <div v-for="(row, index) in form.components" :key="index" class="stock-line-form">
        <RecordSelect v-model="row.item" label="Component" kind="Item" purpose="inventory" /><label
          >Units in one pack<input
            v-model="row.quantity"
            type="number"
            min="1"
            max="100"
            step="1"
            required /></label
        ><label
          >Value per unit · PKR<input
            v-model="row.unit_selling_price"
            type="number"
            min="0.01"
            step="0.01"
            required /></label
        ><button
          v-if="form.components.length > 1"
          type="button"
          class="button quiet"
          :aria-label="`Remove component ${index + 1}`"
          @click="form.components.splice(index, 1)"
        >
          Remove
        </button>
      </div>
      <div class="form-actions">
        <button
          type="button"
          class="button secondary"
          @click="form.components.push({ item: '', quantity: 1, unit_selling_price: '' })"
        >
          Add component</button
        ><button class="button primary" :disabled="command.busy.value">Approve pack version</button>
      </div>
    </form>
    <div class="course-grid stock-pack-grid">
      <article v-for="pack in data.data.value" :key="pack.name" class="course-card">
        <div class="course-cover">
          <Package :size="38" /><span class="status-pill">Version {{ pack.version }}</span>
        </div>
        <div class="course-card-body">
          <p class="eyebrow">{{ pack.pack_code }}</p>
          <h2>{{ pack.title }}</h2>
          <strong>{{ money(pack.selling_price) }}</strong>
          <div v-for="row in pack.components" :key="row.item" class="record-line">
            <span>{{ row.quantity }} × {{ row.title }}</span
            ><span>{{ money(row.unit_selling_price) }} each</span>
          </div>
          <button
            v-if="inventory.data.value?.can_price"
            class="button secondary"
            @click="open(pack)"
          >
            Create new version
          </button>
        </div>
      </article>
    </div>
    <div v-if="data.data.value?.length === 0" class="empty-note">
      A study pack groups stock components. Add your approved books and supplies to the catalog,
      then create the first pack.
    </div></RequestState
  >
</template>

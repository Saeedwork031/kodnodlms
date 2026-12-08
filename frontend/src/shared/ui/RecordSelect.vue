<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue';
import { useResource } from '@/shared/api/resource';
import { useSession } from '@/shared/auth/session';
import NoticeBanner from './NoticeBanner.vue';
interface Option {
  value: string;
  label: string;
}
interface Result {
  options: Option[];
  selected: Option | null;
  page: number;
  total: number;
  has_more: boolean;
}
const props = withDefaults(
  defineProps<{
    modelValue: string | null;
    label: string;
    purpose: string;
    kind: 'Student' | 'Item' | 'Supplier' | 'Invoice';
    student?: string;
    emptyLabel?: string;
    required?: boolean;
    disabled?: boolean;
  }>(),
  { required: true, disabled: false, student: '', emptyLabel: '' },
);
const emit = defineEmits<{ 'update:modelValue': [value: string]; change: [] }>();
const data = useResource<Result>(),
  session = useSession(),
  q = ref(''),
  page = ref(1);
const options = computed(() => {
  const rows = data.data.value?.options || [];
  const selected = data.data.value?.selected;
  return selected?.value === props.modelValue && !rows.some((r) => r.value === selected.value)
    ? [selected, ...rows]
    : rows;
});
async function load(next = 1) {
  page.value = next;
  await data.load('lookups.search', {
    campus: session.selected,
    purpose: props.purpose,
    kind: props.kind,
    q: q.value,
    page: next,
    selected: props.modelValue || '',
    student: props.student,
  });
}
function change(event: Event) {
  const value = (event.target as HTMLSelectElement).value;
  emit('update:modelValue', value);
  emit('change');
}
onMounted(() => load());
watch(
  () => props.student,
  () => {
    data.reset();
    void load();
  },
);
watch(
  () => props.modelValue,
  (value) => {
    if (value && !options.value.some((r) => r.value === value)) void load(page.value);
  },
);
</script>
<template>
  <div class="record-select">
    <label
      >{{ label
      }}<select
        :value="modelValue || ''"
        :required="required"
        :disabled="disabled || data.loading.value"
        @change="change"
      >
        <option value="">{{ emptyLabel || `Choose ${kind.toLowerCase()}` }}</option>
        <option v-for="row in options" :key="row.value" :value="row.value">{{ row.label }}</option>
      </select></label
    >
    <div class="record-search">
      <input
        v-model="q"
        aria-label="Filter records"
        placeholder="Search name or ID"
        :disabled="disabled"
        @keydown.enter.prevent="load()"
      /><button
        type="button"
        class="button quiet"
        :disabled="disabled || data.loading.value"
        @click="load()"
      >
        Search
      </button>
    </div>
    <div v-if="data.data.value && (data.data.value.has_more || page > 1)" class="form-actions">
      <button
        type="button"
        class="button quiet"
        :disabled="page === 1 || data.loading.value"
        @click="load(page - 1)"
      >
        Previous options</button
      ><small>Page {{ page }} · {{ data.data.value.total }} matches</small
      ><button
        type="button"
        class="button quiet"
        :disabled="!data.data.value.has_more || data.loading.value"
        @click="load(page + 1)"
      >
        More options
      </button>
    </div>
    <NoticeBanner :message="data.error.value" kind="error" />
  </div>
</template>
<style scoped>
.record-search {
  display: flex;
  gap: 0.25rem;
  margin-top: 0.25rem;
}
.record-search input {
  min-width: 0;
  flex: 1;
}
.record-select {
  min-width: 0;
}
</style>

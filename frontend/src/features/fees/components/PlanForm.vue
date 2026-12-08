<script setup lang="ts">
import RecordSelect from '@/shared/ui/RecordSelect.vue';
import { computed, reactive, watch } from 'vue';
import { useResource } from '@/shared/api/resource';
import { useSession } from '@/shared/auth/session';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import { schoolToday } from '@/shared/formatters';
import type { Policies, FeeStudent } from '../types';
const props = defineProps<{ options: Policies; students: FeeStudent[]; busy: boolean }>();
const emit = defineEmits<{ save: [value: Record<string, unknown>] }>();
const form = reactive({
  student: '',
  policy: '',
  effective_from: schoolToday().slice(0, 7) + '-01',
  discount_kind: 'Manual',
  discount_percent: '0',
  discount_reason: '',
  sibling: '',
  staff_parent: '',
  waived_items: [] as string[],
  existing_student: true,
  supersedes: '',
});
const selected = computed(() => props.options.policies.find((p) => p.name === form.policy));
const studentPolicies = useResource<Policies>();
const session = useSession();
const prior = computed(() =>
  (studentPolicies.data.value?.plans || []).filter((p) => p.student === form.student),
);
watch(
  () => form.student,
  async (student) => {
    form.supersedes = '';
    studentPolicies.reset();
    if (student) await studentPolicies.load('fees.policies', { campus: session.selected, student });
  },
);
function submit() {
  emit('save', {
    ...form,
    discount_percent: form.discount_kind === 'Manual' ? form.discount_percent : '0',
    sibling: form.discount_kind === 'Sibling' ? form.sibling || null : null,
    staff_parent: form.discount_kind === 'Staff' ? form.staff_parent || null : null,
    supersedes: form.supersedes || null,
    expected_revision: prior.value.find((p) => p.name === form.supersedes)?.revision || null,
  });
}
</script>
<template>
  <form class="inline-form" @submit.prevent="submit">
    <h2>Approve a student fee plan</h2>
    <NoticeBanner :message="studentPolicies.error.value" kind="error" />
    <div class="form-grid">
      <RecordSelect
        v-model="form.student"
        label="Student"
        kind="Student"
        purpose="fees"
        @change="form.supersedes = ''"
      /><label
        >Class policy<select v-model="form.policy" required @change="form.waived_items = []">
          <option value="" disabled>Choose policy</option>
          <option v-for="p in options.policies" :key="p.name" :value="p.name">
            {{ p.title }} · version {{ p.version }}
          </option>
        </select></label
      ><label>Effective from<input v-model="form.effective_from" type="date" required /></label
      ><label
        >Replace prior plan<select v-model="form.supersedes">
          <option value="">New non-overlapping plan</option>
          <option v-for="p in prior" :key="p.name" :value="p.name">
            {{ p.effective_from }} · {{ p.discount_kind }}
          </option>
        </select></label
      >
    </div>
    <p class="form-help">
      Plans follow the approved class tariff effective in each month. Replacements start on the
      first day of a future month.
    </p>
    <div class="form-grid">
      <label
        >Concession<select v-model="form.discount_kind">
          <option value="Manual">Standard / manual discount</option>
          <option>Sibling</option>
          <option>Staff</option>
        </select></label
      ><label v-if="form.discount_kind === 'Manual'"
        >Approved discount (%)<input
          v-model="form.discount_percent"
          type="number"
          min="0"
          :max="selected?.manual_discount_limit || 0"
          step="0.01"
          required /></label
      ><RecordSelect
        v-if="form.discount_kind === 'Sibling'"
        v-model="form.sibling"
        label="Enrolled sibling"
        kind="Student"
        purpose="fees"
      /><label v-if="form.discount_kind === 'Staff'"
        >Staff parent<select v-model="form.staff_parent" required>
          <option value="" disabled>Choose employee</option>
          <option v-for="e in options.employees" :key="e.name" :value="e.name">
            {{ e.employee_name }}
          </option>
        </select></label
      >
    </div>
    <p v-if="form.discount_kind === 'Sibling'" class="form-help">
      A shared recorded or verified guardian and active sibling enrollment are required. Policy
      discount: {{ selected?.sibling_discount || 0 }}%.
    </p>
    <p v-if="form.discount_kind === 'Staff'" class="form-help">
      Approval attests that this employee is the child's parent. Record the relationship evidence
      below. Employment dates are checked for each bill. Policy discount:
      {{ selected?.staff_discount || 0 }}%.
    </p>
    <fieldset v-if="selected?.lines.some((l) => l.waivable)" class="policy-line">
      <legend>Individual item waivers</legend>
      <label
        v-for="item in selected.lines.filter((l) => l.waivable)"
        :key="item.item"
        class="checkbox-label"
        ><input v-model="form.waived_items" type="checkbox" :value="item.item" />{{
          item.label
        }}</label
      >
    </fieldset>
    <label
      >Reason and eligibility evidence<textarea
        v-model="form.discount_reason"
        :required="
          Number(form.discount_percent) > 0 ||
          form.discount_kind !== 'Manual' ||
          form.waived_items.length > 0 ||
          Boolean(form.supersedes)
        "
        minlength="10"
      /></label
    ><label class="checkbox-label"
      ><input v-model="form.existing_student" type="checkbox" />Existing student — no new admission
      charge</label
    ><button class="button primary" :disabled="busy">
      {{ busy ? 'Saving…' : 'Approve student plan' }}
    </button>
  </form>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { ExamDetail } from '../types';

const props = defineProps<{ exam: ExamDetail }>();
const emit = defineEmits<{ changed: [] }>();
const session = useSession();
const command = useCommand();
const criterion = ref(0);
const sourceId = ref('');
const result = ref('');
const eligible = computed(() =>
  props.exam.criteria
    .map((c, index) => ({ ...c, index }))
    .filter((c) => !props.exam.mappings.some((m) => m.criterion_index === c.index)),
);

async function approve() {
  const source = props.exam.sources.find((s) => s.name === sourceId.value);
  if (!source) return;
  const saved = await command.send('assessments.approve_mapping', {
    campus: session.selected,
    exam: props.exam.name,
    expected_revision: props.exam.revision,
    criterion_index: Number(criterion.value),
    source_type: source.source_type,
    source_name: source.name,
  });
  if (saved) {
    result.value = 'Mapping approved. Your teacher can now import scores for review.';
    emit('changed');
  }
}
async function transfer(mapping: string) {
  const saved = await command.send<{ rows: { status: string }[] }>('assessments.import_marks', {
    campus: session.selected,
    exam: props.exam.name,
    expected_revision: props.exam.revision,
    mapping,
    students: props.exam.roster.map((s) => s.student),
  });
  if (saved) {
    const imported = saved.rows.filter((r) => r.status === 'Imported for review').length;
    const missing = saved.rows.filter((r) => r.status === 'Missing completed score').length;
    result.value = `${imported} scores imported · ${missing} learners without a completed score. Review all criteria before requesting release.`;
    emit('changed');
  }
}
</script>
<template>
  <section class="section-panel">
    <h2>Learning scores</h2>
    <p class="form-help">
      An approved mapping converts the latest completed score into a criterion’s maximum. Missing
      work stays unmarked. Imported marks still need independent review.
    </p>
    <NoticeBanner :message="command.error.value" kind="error" />
    <NoticeBanner :message="result" kind="success" />
    <div v-for="mapping in exam.mappings" :key="mapping.name" class="form-actions">
      <p>
        {{ exam.criteria[mapping.criterion_index]?.label }} ←
        {{ exam.sources.find((s) => s.name === mapping.source_name)?.title || mapping.source_type }}
      </p>
      <button
        v-if="exam.state === 'Marking'"
        class="button secondary"
        :disabled="command.busy.value || session.dirty"
        @click="transfer(mapping.name)"
      >
        Import latest scores
      </button>
    </div>
    <form
      v-if="exam.can_manage && exam.state === 'Marking' && !exam.release_version && eligible.length"
      class="form-grid"
      @submit.prevent="approve"
    >
      <label
        >Official criterion<select v-model="criterion" required>
          <option v-for="c in eligible" :key="c.index" :value="c.index">
            {{ c.label }} / {{ c.maximum }}
          </option>
        </select></label
      >
      <label
        >Published learning activity<select v-model="sourceId" required>
          <option value="">Choose homework or quiz</option>
          <option v-for="source in exam.sources" :key="source.name" :value="source.name">
            {{ source.source_type }} · {{ source.title }}
          </option>
        </select></label
      >
      <div class="form-actions">
        <button
          class="button secondary"
          :disabled="command.busy.value || session.dirty || !sourceId"
        >
          Approve score mapping
        </button>
      </div>
    </form>
  </section>
</template>

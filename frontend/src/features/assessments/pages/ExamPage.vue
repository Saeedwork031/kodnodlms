<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { RouterLink, useRoute } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { ExamDetail } from '../types';
import ScoreMapping from '../components/ScoreMapping.vue';
const route = useRoute();
const session = useSession();
const save = useCommand();
const data = useResource<ExamDetail>();
const rows = ref<ExamDetail['roster']>([]);
const reason = ref('');
const overrideReason = ref('');
const success = ref('');
const attendanceRoute = computed(() => ({
  path: '/attendance',
  query: {
    kind: 'Exam',
    slot: data.data.value?.name,
    class: data.data.value?.school_class,
    date: data.data.value?.exam_date,
  },
}));
async function load() {
  const result = await data.load('assessments.detail', {
    campus: session.selected,
    exam: String(route.params.exam),
  });
  if (result) rows.value = result.roster.map((r) => ({ ...r, marks: [...r.marks] }));
}
async function marks() {
  const result = await save.send('assessments.marks', {
    campus: session.selected,
    exam: String(route.params.exam),
    expected_revision: data.data.value?.revision,
    override_reason: overrideReason.value,
    rows: rows.value.map((r) => ({ student: r.student, marks: r.marks, comment: r.comment })),
  });
  if (result) {
    session.dirty = false;
    success.value = 'Marks saved. Request review when attendance and all marks are complete.';
    await load();
  }
}
async function review(action: string) {
  const result = await save.send<{ state: string }>('assessments.review', {
    campus: session.selected,
    exam: String(route.params.exam),
    expected_revision: data.data.value?.revision,
    action,
    reason: reason.value,
  });
  if (result) {
    success.value =
      result.state === 'Released'
        ? 'Official results released to verified students and guardians.'
        : `Exam moved to ${result.state.toLowerCase()}.`;
    reason.value = '';
    session.dirty = false;
    await load();
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    :title="data.data.value?.title || 'Official exam'"
    :description="
      data.data.value
        ? `${data.data.value.exam_date} · ${data.data.value.state} · Result version ${
            data.data.value.release_version || 'not released'
          }`
        : 'Preparing your exam workspace.'
    "
    ><RouterLink v-if="data.data.value" class="button secondary" :to="attendanceRoute"
      >Exam attendance</RouterLink
    ></PageHeading
  ><NoticeBanner :message="save.error.value" kind="error" /><NoticeBanner
    :message="success"
    kind="success"
  /><RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
    ><template v-if="data.data.value"
      ><NoticeBanner
        v-if="data.data.value.review_reason"
        :message="data.data.value.review_reason"
        kind="success"
      /><ScoreMapping :exam="data.data.value" @changed="load" />
      <form @submit.prevent="marks" @input="session.dirty = true">
        <div class="data-table-wrap">
          <table class="data-table marks-table">
            <thead>
              <tr>
                <th>Student</th>
                <th v-for="criterion in data.data.value.criteria" :key="criterion.label">
                  {{ criterion.label }}<small>Out of {{ criterion.maximum }}</small>
                </th>
                <th>Teacher comment</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in rows" :key="row.student">
                <td>
                  <strong>{{ row.student_name }}</strong
                  ><small>{{ row.student }}</small>
                </td>
                <td v-for="(criterion, index) in data.data.value.criteria" :key="criterion.label">
                  <input
                    v-model="row.marks[index]"
                    :aria-label="`${row.student_name} · ${criterion.label}`"
                    type="number"
                    min="0"
                    :max="criterion.maximum"
                    step="0.01"
                    required
                    :disabled="data.data.value.state !== 'Marking' || save.busy.value"
                  />
                </td>
                <td>
                  <input
                    v-model="row.comment"
                    :aria-label="`Comment for ${row.student_name}`"
                    maxlength="500"
                    :disabled="data.data.value.state !== 'Marking' || save.busy.value"
                  />
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <label v-if="data.data.value.state === 'Marking' && data.data.value.mappings.length"
          >Reason for changing imported marks<textarea
            v-model="overrideReason"
            rows="2"
            maxlength="500"
            placeholder="Required when replacing an imported score with a different mark."
          />
        </label>
        <div v-if="data.data.value.state === 'Marking'" class="form-actions">
          <p class="form-help">
            Only released results appear in family portals. An independent principal or owner
            reviews the saved marks.
          </p>
          <button class="button primary" :disabled="save.busy.value">Save all marks</button>
        </div>
      </form>
      <section class="section-panel exam-review">
        <h2>
          {{ data.data.value.state === 'Released' ? 'Results are published' : 'Review & release' }}
        </h2>
        <p class="form-help">
          Exam attendance must be submitted and match the roster.
          {{
            data.data.value.absent_handling === 'Zero'
              ? 'This approved policy records zero marks for absent learners. Make-up exams use a separate approved exam.'
              : 'This approved policy holds release for absent learners until the make-up process is resolved.'
          }}
        </p>
        <div v-if="data.data.value.state === 'Marking'" class="form-actions">
          <button
            class="button secondary"
            :disabled="save.busy.value || session.dirty"
            @click="review('Request review')"
          >
            Request independent review
          </button>
        </div>
        <template v-if="data.data.value.can_manage && data.data.value.state !== 'Marking'"
          ><label
            >Review or correction reason<textarea
              v-model="reason"
              rows="2"
              maxlength="500"
              placeholder="Explain any return or correction to the school record."
            />
          </label>
          <div class="form-actions">
            <button
              v-if="data.data.value.state === 'Review'"
              class="button secondary"
              :disabled="save.busy.value || reason.trim().length < 5"
              @click="review('Return')"
            >
              Return for changes</button
            ><button
              v-if="data.data.value.state === 'Review' && data.data.value.can_release"
              class="button primary"
              :disabled="save.busy.value"
              @click="review('Release')"
            >
              Approve & release results</button
            ><button
              v-if="data.data.value.state === 'Released'"
              class="button secondary"
              :disabled="save.busy.value || reason.trim().length < 5"
              @click="review('Reopen')"
            >
              Open a correction
            </button>
          </div></template
        >
      </section></template
    ></RequestState
  >
</template>

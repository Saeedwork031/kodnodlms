<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { RouterLink, useRouter } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { ExamCard } from '../types';
const session = useSession();
const router = useRouter();
const save = useCommand();
const show = ref<'exam' | 'policy' | null>(null);
const success = ref('');
const promotionGrades = ref('');
const data = useResource<{
  exams: ExamCard[];
  policies: { name: string; title: string; effective_from: string; effective_to: string }[];
  can_manage: boolean;
  can_approve_policy: boolean;
}>();
const masters = useResource<{
  classes: { name: string; class_name: string }[];
  courses: { name: string; course_name: string }[];
  rooms: { name: string; room_name: string }[];
  teachers: { name: string; full_name: string }[];
}>();
const form = reactive({
  title: '',
  school_class: '',
  course: '',
  room: '',
  teacher: '',
  policy: '',
  exam_date: '',
  starts_at: '14:00',
  ends_at: '15:00',
  criteria: [
    { label: 'Written work', maximum: 80 },
    { label: 'Reasoning', maximum: 20 },
  ],
});
const policy = reactive({
  title: '',
  effective_from: '',
  effective_to: '',
  absent_handling: 'Zero',
  bands: [
    { grade: 'A', threshold: 80 },
    { grade: 'B', threshold: 60 },
    { grade: 'F', threshold: 0 },
  ],
});
async function load() {
  const result = await data.load('assessments.workspace', { campus: session.selected });
  if (result?.can_manage) await masters.load('academics.workspace', { campus: session.selected });
}
async function createExam() {
  const result = await save.send<{ exam: string }>('assessments.create', {
    campus: session.selected,
    ...form,
  });
  if (result) {
    session.dirty = false;
    await router.push(`/exams/${result.exam}`);
  }
}
async function approvePolicy() {
  const result = await save.send<{ policy: string }>('assessments.policy', {
    campus: session.selected,
    ...policy,
    promotion_grades: promotionGrades.value
      .split(',')
      .map((g) => g.trim())
      .filter(Boolean),
  });
  if (result) {
    session.dirty = false;
    show.value = null;
    form.policy = result.policy;
    success.value = 'Grading policy approved for the selected dates.';
    await load();
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="A fair picture of progress."
    description="Prepare marks, review them together, and release results with confidence."
    ><div v-if="data.data.value?.can_manage" class="footer-actions">
      <button
        v-if="data.data.value.can_approve_policy"
        class="button secondary"
        @click="show = show === 'policy' ? null : 'policy'"
      >
        Grading policy</button
      ><button class="button primary" @click="show = show === 'exam' ? null : 'exam'">
        Schedule exam
      </button>
    </div></PageHeading
  ><NoticeBanner :message="save.error.value || masters.error.value" kind="error" /><NoticeBanner
    :message="success"
    kind="success"
  /><RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
    ><form
      v-if="show === 'policy'"
      class="section-panel homework-form"
      @submit.prevent="approvePolicy"
      @input="session.dirty = true"
    >
      <h2>Approve a grading policy</h2>
      <p class="form-help">
        Review each threshold. A new policy preserves the grading rules on existing results.
      </p>
      <label
        >Policy title<input v-model="policy.title" required minlength="2" maxlength="100"
      /></label>
      <div class="form-grid">
        <label>Effective from<input v-model="policy.effective_from" type="date" required /></label
        ><label
          >Effective through<input v-model="policy.effective_to" type="date" required
        /></label>
      </div>
      <label
        >Absent students<select v-model="policy.absent_handling">
          <option value="Zero">Release a zero with the absence recorded</option>
          <option value="Defer">Hold release until an approved make-up is resolved</option>
        </select></label
      >
      <div v-for="(band, index) in policy.bands" :key="index" class="form-grid">
        <label>Grade code<input v-model="band.grade" required maxlength="8" /></label
        ><label
          >Minimum percentage<input
            v-model.number="band.threshold"
            type="number"
            min="0"
            max="100"
            required
        /></label>
      </div>
      <div class="form-actions">
        <button
          type="button"
          class="button secondary"
          :disabled="policy.bands.length >= 12"
          @click="policy.bands.push({ grade: '', threshold: 0 })"
        >
          Add grade</button
        ><button class="button primary" :disabled="save.busy.value">Approve grading policy</button>
      </div>
      <label
        >Grades permitting promotion from this assessment<input
          v-model="promotionGrades"
          placeholder="For example A, B — leave empty to keep promotion unconfigured"
        /><small
          >Only use this rule for the school's designated promotion assessment. A manager must
          select its released result when promoting a student.</small
        ></label
      >
    </form>
    <form
      v-if="show === 'exam'"
      class="section-panel homework-form"
      @submit.prevent="createExam"
      @input="session.dirty = true"
    >
      <h2>Schedule an official exam</h2>
      <p v-if="!data.data.value?.policies.length" class="form-help">
        An owner or principal must approve a grading policy first.
      </p>
      <label>Exam title<input v-model="form.title" required minlength="2" maxlength="120" /></label>
      <div class="form-grid">
        <label
          >Class<select v-model="form.school_class" required>
            <option disabled value="">Choose class</option>
            <option v-for="c in masters.data.value?.classes" :key="c.name" :value="c.name">
              {{ c.class_name }}
            </option>
          </select></label
        ><label
          >Subject<select v-model="form.course" required>
            <option disabled value="">Choose subject</option>
            <option v-for="c in masters.data.value?.courses" :key="c.name" :value="c.name">
              {{ c.course_name.split(' · ')[0] }}
            </option>
          </select></label
        ><label
          >Room<select v-model="form.room" required>
            <option disabled value="">Choose room</option>
            <option v-for="r in masters.data.value?.rooms" :key="r.name" :value="r.name">
              {{ r.room_name.split(' · ')[0] }}
            </option>
          </select></label
        ><label
          >Examiner<select v-model="form.teacher" required>
            <option disabled value="">Choose teacher</option>
            <option v-for="t in masters.data.value?.teachers" :key="t.name" :value="t.name">
              {{ t.full_name }}
            </option>
          </select></label
        ><label
          >Grading policy<select v-model="form.policy" required>
            <option disabled value="">Choose approved policy</option>
            <option v-for="p in data.data.value?.policies" :key="p.name" :value="p.name">
              {{ p.title }}
            </option>
          </select></label
        ><label>Exam date<input v-model="form.exam_date" type="date" required /></label
        ><label>Starts at<input v-model="form.starts_at" type="time" required /></label
        ><label>Ends at<input v-model="form.ends_at" type="time" required /></label>
      </div>
      <h3>Assessment criteria</h3>
      <div v-for="(criterion, index) in form.criteria" :key="index" class="form-grid">
        <label
          >Criterion<input
            v-model="criterion.label"
            required
            minlength="2"
            maxlength="100" /></label
        ><label
          >Maximum marks<input
            v-model.number="criterion.maximum"
            type="number"
            min="1"
            max="1000"
            required
        /></label>
      </div>
      <div class="form-actions">
        <button
          class="button secondary"
          type="button"
          :disabled="form.criteria.length >= 10"
          @click="form.criteria.push({ label: '', maximum: 10 })"
        >
          Add criterion</button
        ><button
          class="button primary"
          :disabled="save.busy.value || !data.data.value?.policies.length"
        >
          Schedule exam
        </button>
      </div>
    </form>
    <div class="data-table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Exam</th>
            <th>Date</th>
            <th>Review stage</th>
            <th>Published version</th>
            <th />
          </tr>
        </thead>
        <tbody>
          <tr v-for="exam in data.data.value?.exams" :key="exam.name">
            <td>
              <strong>{{ exam.title }}</strong>
            </td>
            <td>{{ exam.exam_date }}</td>
            <td>
              <span :class="['badge', exam.state === 'Released' ? 'success' : 'pending']">{{
                exam.state
              }}</span>
            </td>
            <td>{{ exam.release_version || 'Not released' }}</td>
            <td>
              <RouterLink class="text-link" :to="`/exams/${exam.name}`">Open exam →</RouterLink>
            </td>
          </tr>
          <tr v-if="!data.data.value?.exams.length">
            <td colspan="5" class="table-empty">No exams scheduled for your classes yet.</td>
          </tr>
        </tbody>
      </table>
    </div></RequestState
  >
</template>

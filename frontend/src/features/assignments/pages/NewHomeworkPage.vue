<script setup lang="ts">
import { computed, onMounted, reactive, watch, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { Plus, Trash2 } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { readImage } from '@/shared/validation/image';
import { useCommand } from '@/shared/api/useCommand';
import type { CourseCard, CourseDetail } from '@/features/courses';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
const session = useSession();
const route = useRoute();
const router = useRouter();
const save = useCommand();
const courses = useResource<{ courses: CourseCard[] }>();
const course = useResource<CourseDetail>();
const form = reactive({
  course_link: String(route.query.course || ''),
  lesson: '',
  title: '',
  instructions: '',
  image_base64: null as string | null,
  due_at: '',
  late_policy: 'Reject',
  max_versions: 1,
  pass_percent: 50,
  rubric: [
    { label: 'Understanding', max_points: 6 },
    { label: 'Explanation', max_points: 4 },
  ],
});
const lessons = computed(() => course.data.value?.chapters.flatMap((c) => c.lessons) || []);
const uploadError = ref('');
async function selectImage(event: Event) {
  uploadError.value = '';
  form.image_base64 = null;
  const file = (event.target as HTMLInputElement).files?.[0];
  if (file) {
    try {
      form.image_base64 = await readImage(file);
    } catch (e) {
      uploadError.value = e instanceof Error ? e.message : 'Could not read image.';
    }
  }
}
const maximum = computed(() => form.rubric.reduce((n, r) => n + Number(r.max_points), 0));
async function loadCourse() {
  course.reset();
  form.lesson = '';
  if (form.course_link)
    await course.load('courses.detail', {
      campus: session.selected,
      course_link: form.course_link,
    });
}
async function load() {
  await courses.load('courses.workspace', { campus: session.selected });
  if (form.course_link) await loadCourse();
}
async function submit() {
  const result = await save.send<{ homework: string }>('assignments.create', {
    campus: session.selected,
    ...form,
  });
  if (result) {
    session.dirty = false;
    await router.push(`/homework/${result.homework}`);
  }
}
watch(form, () => {
  session.dirty = true;
});
onMounted(load);
</script>
<template>
  <PageHeading
    title="Make room for practice."
    description="Start with a clear question, a fair rubric, and a deadline everyone can see."
  /><NoticeBanner :message="save.error.value || uploadError" kind="error" /><RequestState
    :loading="courses.loading.value"
    :error="courses.error.value"
    @retry="load"
    ><form class="section-panel homework-form" @submit.prevent="submit">
      <div class="form-grid">
        <label
          >Course<select v-model="form.course_link" required @change="loadCourse">
            <option disabled value="">Choose a course</option>
            <option v-for="c in courses.data.value?.courses" :key="c.name" :value="c.name">
              {{ c.title }} · {{ c.class_name }}
            </option>
          </select></label
        ><label
          >Lesson<select v-model="form.lesson" required :disabled="course.loading.value">
            <option disabled value="">Choose a lesson</option>
            <option v-for="lesson in lessons" :key="lesson.name" :value="lesson.name">
              {{ lesson.title }}
            </option>
          </select></label
        >
      </div>
      <NoticeBanner :message="course.error.value" kind="error" /><label
        >Homework title<input
          v-model="form.title"
          required
          minlength="2"
          maxlength="120"
          placeholder="A question worth exploring" /></label
      ><label
        >Instructions<textarea
          v-model="form.instructions"
          required
          minlength="5"
          maxlength="20000"
          rows="6"
          placeholder="What should students explore, explain, or create?"
        /></label
      ><label
        >Optional worksheet image<input
          type="file"
          accept="image/png,image/jpeg"
          @change="selectImage"
        /><small>PNG or JPEG, up to 5 MB. Only your enrolled class can open it.</small></label
      >
      <div class="form-grid">
        <label
          >Due date and time<input v-model="form.due_at" type="datetime-local" required /><small
            >Campus time zone: {{ session.campus?.timezone }}.</small
          ></label
        ><label
          >Late submissions<select v-model="form.late_policy">
            <option value="Reject">Close at the deadline</option>
            <option value="Allow">Accept and mark late</option>
          </select></label
        ><label
          >Maximum submission versions<input
            v-model.number="form.max_versions"
            type="number"
            min="1"
            max="10"
            required /></label
        ><label
          >Pass threshold (%)<input
            v-model.number="form.pass_percent"
            type="number"
            min="0"
            max="100"
            step="0.01"
            required
        /></label>
      </div>
      <div class="section-divider" />
      <div class="section-title-row">
        <div>
          <h2>A clear rubric</h2>
          <p class="form-help">
            {{ maximum }} points available. Students see these criteria before they submit.
          </p>
        </div>
        <button
          class="button secondary"
          type="button"
          :disabled="form.rubric.length >= 12"
          @click="form.rubric.push({ label: '', max_points: 5 })"
        >
          <Plus :size="16" />Add criterion
        </button>
      </div>
      <div v-for="(criterion, index) in form.rubric" :key="index" class="rubric-row">
        <label
          >Criterion {{ index + 1
          }}<input v-model="criterion.label" minlength="2" maxlength="100" required /></label
        ><label
          >Points<input
            v-model.number="criterion.max_points"
            type="number"
            min="1"
            max="100"
            required /></label
        ><button
          class="icon-button"
          type="button"
          :aria-label="`Remove criterion ${index + 1}`"
          :disabled="form.rubric.length === 1"
          @click="form.rubric.splice(index, 1)"
        >
          <Trash2 :size="17" />
        </button>
      </div>
      <p class="form-help">
        Publishing locks the question, rubric, and submission policy. Required homework cannot be
        added to a lesson students have already completed.
      </p>
      <div class="form-actions">
        <button class="button primary" :disabled="save.busy.value">
          {{ save.busy.value ? 'Saving…' : 'Save homework draft' }}
        </button>
      </div>
    </form></RequestState
  >
</template>

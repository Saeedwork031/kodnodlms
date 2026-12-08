<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { useRoute, RouterLink } from 'vue-router';
import { Check, Lock, BookOpen } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { command, newKey } from '@/shared/api/client';
import type { CourseDetail } from '../types';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
const session = useSession();
const route = useRoute();
const data = useResource<CourseDetail>();
const selected = ref('');
const showForm = ref(false);
const busy = ref(false);
const error = ref('');
const success = ref('');
const form = reactive({
  kind: 'Chapter',
  chapter: '',
  title: '',
  body: '',
  idempotency_key: newKey(),
});
const current = computed(() =>
  data.data.value?.chapters.flatMap((c) => c.lessons).find((l) => l.name === selected.value),
);
async function load() {
  const result = await data.load('courses.detail', {
    campus: session.selected,
    course_link: String(route.params.course),
  });
  if (!result?.chapters.some((c) => c.lessons.some((l) => l.name === selected.value)))
    selected.value =
      result?.chapters.flatMap((c) => c.lessons).find((l) => !l.complete && !l.locked)?.name ||
      result?.chapters[0]?.lessons[0]?.name ||
      '';
  form.chapter ||= result?.chapters[0]?.name || '';
}
const pendingKeys = new Map<string, string>();
async function action(method: string, payload: Record<string, unknown>, message: string) {
  busy.value = true;
  error.value = '';
  try {
    const fingerprint = JSON.stringify([session.selected, route.params.course, method, payload]);
    if (!pendingKeys.has(fingerprint)) pendingKeys.set(fingerprint, newKey());
    const result = await command<Record<string, unknown>>(method, {
      campus: session.selected,
      course_link: String(route.params.course),
      idempotency_key: pendingKeys.get(fingerprint),
      ...payload,
    });
    pendingKeys.delete(fingerprint);
    success.value = message;
    await load();
    return result;
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not save this change.';
  } finally {
    busy.value = false;
  }
}
async function add() {
  const result = await action(
    'courses.outline',
    { ...form, chapter: form.chapter || null, expected_revision: data.data.value?.revision },
    'Course outline saved.',
  );
  if (result) {
    form.title = '';
    form.body = '';
    form.idempotency_key = newKey();
    showForm.value = false;
  }
}
async function publish() {
  await action(
    'courses.publish',
    { expected_revision: data.data.value?.revision, published: !data.data.value?.published },
    data.data.value?.published
      ? 'Course is now hidden from learners.'
      : 'Course published. Sync your class accounts to open access.',
  );
}
async function sync() {
  const result = await action('courses.sync', {}, 'Class enrollment synchronized.');
  if (result)
    success.value = `${result.enrolled} ${
      result.enrolled === 1 ? 'learner enrolled' : 'learners enrolled'
    }. ${
      (result.missing_student_accounts as string[])?.length || 0
    } students still need a verified account.`;
}
async function complete() {
  if (current.value)
    await action(
      'courses.progress',
      { lesson: current.value.name },
      'Progress saved. Keep your curiosity going.',
    );
}
onMounted(load);
</script>
<template>
  <PageHeading
    :title="data.data.value?.title || 'Your course'"
    :description="data.data.value?.introduction || 'A new chapter in learning.'"
    ><div v-if="data.data.value?.can_edit" class="footer-actions">
      <RouterLink class="button secondary" :to="`/homework/new?course=${data.data.value.name}`"
        >Set homework</RouterLink
      ><RouterLink class="button secondary" :to="`/quizzes/new?course=${data.data.value.name}`"
        >Build a quiz</RouterLink
      ><button class="button secondary" :disabled="busy" @click="showForm = !showForm">
        Add to outline</button
      ><button class="button primary" :disabled="busy" @click="publish">
        {{ data.data.value.published ? 'Unpublish' : 'Publish course' }}
      </button>
    </div></PageHeading
  ><NoticeBanner :message="error" kind="error" /><NoticeBanner
    :message="success"
    kind="success"
  /><RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
    ><template v-if="data.data.value"
      ><div
        v-if="data.data.value.can_edit && data.data.value.published"
        class="learning-access-bar"
      >
        <p>Only currently enrolled students with verified accounts receive access.</p>
        <button class="button secondary" :disabled="busy" @click="sync">
          Sync class enrollment
        </button>
      </div>
      <form v-if="showForm" class="inline-form" @submit.prevent="add">
        <h2>Build the next step</h2>
        <div class="form-grid">
          <label
            >Add<select v-model="form.kind">
              <option>Chapter</option>
              <option>Lesson</option>
            </select></label
          ><label v-if="form.kind === 'Lesson'"
            >Chapter<select v-model="form.chapter" required>
              <option v-for="c in data.data.value.chapters" :key="c.name" :value="c.name">
                {{ c.title }}
              </option>
            </select></label
          ><label>Title<input v-model="form.title" required minlength="2" maxlength="120" /></label>
        </div>
        <label v-if="form.kind === 'Lesson'"
          >Lesson text<textarea v-model="form.body" required rows="8" maxlength="50000" />
        </label>
        <p class="form-help">
          Course outlines are preserved once learners enroll. Use a new course version for changes
          to enrolled content.
        </p>
        <button class="button primary" :disabled="busy">Save to outline</button>
      </form>
      <div class="learning-layout">
        <aside class="course-outline" aria-label="Course outline">
          <div class="outline-title"><BookOpen :size="19" /><strong>Course outline</strong></div>
          <div v-if="data.data.value.progress !== null" class="outline-progress">
            <strong>{{ data.data.value.progress }}% complete</strong>
            <div
              class="progress-track"
              role="progressbar"
              aria-label="Course completion"
              :aria-valuenow="data.data.value.progress"
              aria-valuemin="0"
              aria-valuemax="100"
            >
              <span :style="{ width: `${data.data.value.progress}%` }" />
            </div>
          </div>
          <section v-for="chapter in data.data.value.chapters" :key="chapter.name">
            <h3>{{ chapter.title }}</h3>
            <button
              v-for="lesson in chapter.lessons"
              :key="lesson.name"
              :class="['outline-lesson', { active: selected === lesson.name }]"
              :disabled="lesson.locked"
              @click="selected = lesson.name"
            >
              <Check v-if="lesson.complete" :size="16" /><Lock
                v-else-if="lesson.locked"
                :size="15"
              /><span v-else class="lesson-marker" /><span>{{ lesson.title }}</span>
            </button>
          </section>
          <p v-if="!data.data.value.chapters.length" class="form-help">
            Add your first chapter to begin.
          </p>
        </aside>
        <article v-if="current" class="lesson-reader">
          <p class="eyebrow">{{ current.complete ? 'COMPLETED LESSON' : 'YOUR NEXT STEP' }}</p>
          <h2>{{ current.title }}</h2>
          <div class="lesson-text">{{ current.body }}</div>
          <div v-if="current.homework.length || current.quizzes.length" class="lesson-homework">
            <h3>Put your thinking into practice</h3>
            <RouterLink
              v-for="homework in current.homework"
              :key="homework.name"
              class="text-link"
              :to="`/homework/${homework.name}`"
              >{{ homework.title }} →</RouterLink
            ><RouterLink
              v-for="quiz in current.quizzes"
              :key="quiz.name"
              class="text-link"
              :to="`/quizzes/${quiz.name}`"
              >{{ quiz.title }} →</RouterLink
            >
            <p class="form-help">
              Complete required homework and quizzes before marking this lesson complete.
            </p>
          </div>
          <div class="reader-footer">
            <button
              v-if="data.data.value.can_complete && !current.complete"
              class="button primary"
              :disabled="busy || current.locked"
              @click="complete"
            >
              <Check :size="17" />{{ busy ? 'Saving progress…' : 'Mark lesson complete' }}</button
            ><span v-else-if="current.complete" class="badge success">Progress saved</span>
          </div>
        </article>
        <article v-else class="lesson-reader empty-reader">
          <BookOpen :size="36" />
          <h2>A space for discovery</h2>
          <p>Choose a lesson from the outline, or add your first lesson.</p>
        </article>
      </div></template
    ></RequestState
  >
</template>

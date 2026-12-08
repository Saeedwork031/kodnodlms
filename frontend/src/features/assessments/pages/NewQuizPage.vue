<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import type { CourseDetail } from '@/features/courses';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
interface BankQuestion {
  name: string;
  prompt: string;
  marks: number;
  options: string[];
  correct_options: number[];
}
const route = useRoute();
const router = useRouter();
const session = useSession();
const save = useCommand();
const course = useResource<CourseDetail>();
const bank = useResource<BankQuestion[]>();
const success = ref('');
const courseLink = String(route.query.course || '');
const form = reactive({
  lesson: '',
  title: '',
  questions: [] as string[],
  duration_seconds: 600,
  max_attempts: 2,
  passing_percent: 60,
});
const question = reactive({
  prompt: '',
  options: ['', '', '', ''],
  correct_options: [] as number[],
  marks: 5,
});
async function load() {
  await course.load('courses.detail', { campus: session.selected, course_link: courseLink });
  await bank.load('quizzes.bank', { campus: session.selected, course_link: courseLink });
}
async function addQuestion() {
  const options = question.options.map((v) => v.trim());
  if (options.some((v) => !v)) {
    save.error.value = 'Fill every answer option, or remove unused options.';
    return;
  }
  const result = await save.send<{ question: string }>('quizzes.question', {
    campus: session.selected,
    course_link: courseLink,
    ...question,
    options,
  });
  if (result) {
    form.questions.push(result.question);
    question.prompt = '';
    question.options = ['', '', '', ''];
    question.correct_options = [];
    success.value = 'Question saved in this course’s bank.';
    await bank.load('quizzes.bank', { campus: session.selected, course_link: courseLink });
  }
}
async function create() {
  const result = await save.send<{ quiz_link: string }>('quizzes.create', {
    campus: session.selected,
    course_link: courseLink,
    ...form,
  });
  if (result) {
    session.dirty = false;
    await router.push(`/quizzes/${result.quiz_link}`);
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="A moment to check understanding."
    :description="course.data.value?.title || 'Open the course you teach to build a quiz.'"
  /><NoticeBanner :message="save.error.value" kind="error" /><NoticeBanner
    :message="success"
    kind="success"
  /><RequestState
    :loading="course.loading.value || bank.loading.value"
    :error="course.error.value || bank.error.value"
    @retry="load"
    ><div v-if="course.data.value?.can_edit" class="quiz-builder">
      <form
        class="section-panel homework-form"
        @submit.prevent="create"
        @input="session.dirty = true"
      >
        <h2>The quiz</h2>
        <label
          >Quiz title<input v-model="form.title" required minlength="2" maxlength="120" /></label
        ><label
          >Lesson<select v-model="form.lesson" required>
            <option disabled value="">Choose a lesson</option>
            <option
              v-for="lesson in course.data.value.chapters.flatMap((c) => c.lessons)"
              :key="lesson.name"
              :value="lesson.name"
            >
              {{ lesson.title }}
            </option>
          </select></label
        >
        <div class="form-grid">
          <label
            >Time limit (seconds)<input
              v-model.number="form.duration_seconds"
              type="number"
              min="60"
              max="7200"
              required /></label
          ><label
            >Maximum attempts<input
              v-model.number="form.max_attempts"
              type="number"
              min="1"
              max="10"
              required /></label
          ><label
            >Passing percentage<input
              v-model.number="form.passing_percent"
              type="number"
              min="1"
              max="100"
              required
          /></label>
        </div>
        <h3>Select from your question bank</h3>
        <label v-for="item in bank.data.value" :key="item.name" class="bank-question"
          ><input v-model="form.questions" type="checkbox" :value="item.name" /><span
            >{{ item.prompt
            }}<small>{{ item.marks }} points · {{ item.options.length }} options</small></span
          ></label
        >
        <p v-if="!bank.data.value?.length" class="form-help">
          Add your first question in the question builder.
        </p>
        <button class="button primary" :disabled="save.busy.value || !form.questions.length">
          Save quiz draft
        </button>
        <p class="form-help">
          Questions and timing rules are preserved after publishing. Expired attempts count toward
          the attempt limit and are not graded.
        </p>
      </form>
      <form
        class="section-panel homework-form"
        @submit.prevent="addQuestion"
        @input="session.dirty = true"
      >
        <h2>Build a question</h2>
        <label
          >Question<textarea
            v-model="question.prompt"
            rows="4"
            required
            minlength="3"
            maxlength="10000"
          />
        </label>
        <p class="form-help">
          Write clear choices. Select every correct answer; answer keys are visible only to
          authorized teaching staff.
        </p>
        <div v-for="(_, index) in question.options" :key="index" class="question-option-editor">
          <label :for="`option-${index}`">Option {{ index + 1 }}</label
          ><input
            :id="`option-${index}`"
            v-model="question.options[index]"
            required
            maxlength="500"
          /><label class="correct-answer"
            ><input
              v-model="question.correct_options"
              type="checkbox"
              :value="index + 1"
            />Correct</label
          >
        </div>
        <div class="form-actions">
          <button
            type="button"
            class="button secondary"
            :disabled="question.options.length <= 2"
            @click="
              question.options.pop();
              question.correct_options = question.correct_options.filter(
                (n) => n <= question.options.length,
              );
            "
          >
            Remove last option</button
          ><button
            type="button"
            class="button secondary"
            :disabled="question.options.length >= 10"
            @click="question.options.push('')"
          >
            Add option
          </button>
        </div>
        <label
          >Marks<input
            v-model.number="question.marks"
            type="number"
            min="1"
            max="100"
            required /></label
        ><button
          class="button secondary"
          :disabled="save.busy.value || !question.correct_options.length"
        >
          Save to question bank
        </button>
      </form>
    </div></RequestState
  >
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue';
import { RouterLink, useRoute } from 'vue-router';
import { Clock3, Check } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { QuizDetail, QuizAttempt } from '../quiz-types';
const route = useRoute();
const session = useSession();
const save = useCommand();
const data = useResource<QuizDetail>();
const answers = reactive<Record<string, number[]>>({});
const success = ref('');
const remaining = ref(0);
let timer: ReturnType<typeof setInterval> | undefined;
let expiry = 0;
const active = computed(() => data.data.value?.attempts.find((a) => a.state === 'Started'));
const clock = computed(
  () => `${Math.floor(remaining.value / 60)}:${String(remaining.value % 60).padStart(2, '0')}`,
);
async function load() {
  const result = await data.load('quizzes.detail', {
    campus: session.selected,
    quiz_link: String(route.params.quiz),
  });
  if (!result) return;
  for (const key of Object.keys(answers)) delete answers[key];
  for (const q of result.questions)
    answers[q.name] = result.answers.find((a) => a.question === q.name)?.selected || [];
  remaining.value = active.value?.remaining_seconds || 0;
  expiry = performance.now() + remaining.value * 1000;
  if (timer) clearInterval(timer);
  if (active.value)
    timer = setInterval(() => {
      remaining.value = Math.max(0, Math.ceil((expiry - performance.now()) / 1000));
      if (!remaining.value) {
        if (timer) clearInterval(timer);
        session.dirty = false;
        void load();
      }
    }, 500);
}
async function start() {
  const result = await save.send('quizzes.start', {
    campus: session.selected,
    quiz_link: String(route.params.quiz),
  });
  if (result) {
    success.value = 'Your attempt has started. Save your answers as you work.';
    await load();
  }
}
async function publish() {
  const result = await save.send('quizzes.publish', {
    campus: session.selected,
    quiz_link: String(route.params.quiz),
    expected_revision: data.data.value?.revision,
  });
  if (result) {
    success.value = 'Quiz published with the approved timing and attempt rules.';
    await load();
  }
}
function choose(question: string, option: number, multiple: boolean, event: Event) {
  const selected = (event.target as HTMLInputElement).checked;
  if (multiple)
    answers[question] = selected
      ? [...(answers[question] || []), option]
      : (answers[question] || []).filter((v) => v !== option);
  else answers[question] = selected ? [option] : [];
  session.dirty = true;
}
async function submit(finish: boolean) {
  if (!active.value) return;
  const result = await save.send<QuizAttempt>(finish ? 'quizzes.finish' : 'quizzes.save', {
    campus: session.selected,
    attempt: active.value.name,
    expected_revision: active.value.revision,
    answers: Object.entries(answers).map(([question, selected]) => ({ question, selected })),
  });
  if (result) {
    session.dirty = false;
    success.value =
      result.state === 'Expired'
        ? 'Time expired. This attempt was not graded.'
        : finish
        ? 'Your quiz result is saved.'
        : 'Answers saved. Continue when you’re ready.';
    await load();
  }
}
onMounted(load);
onUnmounted(() => {
  if (timer) clearInterval(timer);
});
</script>
<template>
  <PageHeading
    :title="data.data.value?.title || 'Your quiz'"
    description="Take a breath. Read carefully. Show what you understand."
    ><RouterLink
      v-if="data.data.value"
      class="button secondary"
      :to="`/learning/${data.data.value.course_link}`"
      >Back to course</RouterLink
    ></PageHeading
  ><NoticeBanner :message="save.error.value" kind="error" /><NoticeBanner
    :message="success"
    kind="success"
  /><RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
    ><template v-if="data.data.value"
      ><section class="section-panel quiz-summary">
        <div>
          <p class="eyebrow">{{ data.data.value.state }} · PRACTICE QUIZ</p>
          <h2>
            {{ data.data.value.duration_seconds / 60 }} minutes ·
            {{ data.data.value.max_attempts }}
            {{ data.data.value.max_attempts === 1 ? 'attempt' : 'attempts' }}
          </h2>
          <p>
            Pass threshold {{ data.data.value.passing_percent }}%. These are learning scores;
            official school results require a separate review and release.
          </p>
        </div>
        <span v-if="active && !data.data.value.can_manage" class="quiz-timer" aria-live="off"
          ><Clock3 :size="20" />{{ clock }}</span
        ><button
          v-if="data.data.value.can_manage && data.data.value.state === 'Draft'"
          class="button primary"
          :disabled="save.busy.value"
          @click="publish"
        >
          Publish quiz</button
        ><button
          v-if="
            !data.data.value.can_manage &&
            !active &&
            data.data.value.attempts.length < data.data.value.max_attempts
          "
          class="button primary"
          :disabled="save.busy.value"
          @click="start"
        >
          Start attempt
        </button>
      </section>
      <p v-if="active && !data.data.value.can_manage" class="form-help">
        The timer continues if you leave or reload. Submit before it ends; the server checks the
        deadline.
      </p>
      <form v-if="data.data.value.questions.length" @submit.prevent="submit(true)">
        <section
          v-for="(question, index) in data.data.value.questions"
          :key="question.name"
          class="section-panel quiz-question"
        >
          <div class="section-title-row">
            <p class="eyebrow">QUESTION {{ index + 1 }}</p>
            <span class="badge">{{ question.marks }} points</span>
          </div>
          <h2>{{ question.prompt }}</h2>
          <p class="form-help">
            {{ question.multiple ? 'Choose all correct answers.' : 'Choose one answer.' }}
          </p>
          <label
            v-for="option in question.options"
            :key="option.number"
            :class="['quiz-choice', { selected: answers[question.name]?.includes(option.number) }]"
            ><input
              :type="question.multiple ? 'checkbox' : 'radio'"
              :name="question.name"
              :checked="answers[question.name]?.includes(option.number)"
              :disabled="data.data.value.can_manage || save.busy.value || remaining === 0"
              @change="choose(question.name, option.number, question.multiple, $event)"
            /><span>{{ option.text }}</span></label
          >
        </section>
        <div v-if="active && !data.data.value.can_manage" class="form-actions">
          <button
            type="button"
            class="button secondary"
            :disabled="save.busy.value || remaining === 0"
            @click="submit(false)"
          >
            Save answers</button
          ><button class="button primary" :disabled="save.busy.value || remaining === 0">
            <Check :size="16" />Submit quiz
          </button>
        </div>
      </form>
      <section v-if="data.data.value.attempts.length" class="section-panel quiz-attempts">
        <h2>{{ data.data.value.can_manage ? 'Class attempts' : 'Your attempts' }}</h2>
        <div v-for="attempt in data.data.value.attempts" :key="attempt.name" class="followup-row">
          <div>
            <strong>{{ attempt.student_name || 'Attempt ' + attempt.attempt_number }}</strong
            ><small>{{
              attempt.state === 'Expired' ? 'Time expired · not graded' : attempt.state
            }}</small>
          </div>
          <span
            v-if="attempt.state === 'Submitted'"
            :class="['badge', attempt.passed ? 'success' : 'pending']"
            >{{ attempt.score }} / {{ attempt.maximum_score }} ·
            {{ attempt.passed ? 'Passed' : 'Keep practising' }}</span
          ><span v-else class="badge">{{ attempt.state }}</span>
        </div>
      </section></template
    ></RequestState
  >
</template>

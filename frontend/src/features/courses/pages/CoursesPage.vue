<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { RouterLink, useRouter } from 'vue-router';
import { BookOpen, ArrowRight, Plus } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { command, newKey } from '@/shared/api/client';
import type { SchoolClass } from '@/shared/contracts';
import type { CourseCard } from '../types';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
const session = useSession();
const router = useRouter();
const data = useResource<{ courses: CourseCard[]; can_create: boolean }>();
const classes = useResource<SchoolClass[]>();
const showForm = ref(false);
const error = ref('');
const busy = ref(false);
const form = reactive({
  school_class: '',
  title: '',
  introduction: '',
  description: '',
  sequence_required: true,
  idempotency_key: newKey(),
});
async function load() {
  const result = await data.load('courses.workspace', { campus: session.selected });
  if (result?.can_create) {
    const available = await classes.load('school.classes', { campus: session.selected });
    form.school_class = available?.[0]?.name || '';
  }
}
async function create() {
  busy.value = true;
  error.value = '';
  try {
    const result = await command<{ course_link: string }>('courses.create', {
      ...form,
      campus: session.selected,
    });
    await router.push(`/learning/${result.course_link}`);
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not create course.';
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="A little more curiosity, every day."
    description="Lessons, practice, and progress that stays with each learner."
    ><button
      v-if="data.data.value?.can_create"
      class="button primary"
      @click="showForm = !showForm"
    >
      <Plus :size="17" />Create a course
    </button></PageHeading
  ><NoticeBanner :message="error" kind="error" />
  <form v-if="showForm" class="inline-form" @submit.prevent="create">
    <h2>What will your class discover?</h2>
    <div class="form-grid">
      <label
        >Course title<input v-model="form.title" required minlength="3" maxlength="120" /></label
      ><label
        >Class<select v-model="form.school_class" required>
          <option v-for="c in classes.data.value" :key="c.name" :value="c.name">
            {{ c.class_name }}
          </option>
        </select></label
      ><label
        >Short introduction<input
          v-model="form.introduction"
          required
          minlength="10"
          maxlength="500" /></label
      ><label
        >Description<textarea
          v-model="form.description"
          required
          minlength="10"
          maxlength="10000"
          rows="3"
        />
      </label>
    </div>
    <label class="checkbox-label"
      ><input v-model="form.sequence_required" type="checkbox" />Complete lessons in order</label
    ><button class="button primary" :disabled="busy">
      {{ busy ? 'Creating…' : 'Create draft course' }}
    </button>
  </form>
  <RequestState
    :loading="data.loading.value"
    :error="data.error.value"
    :empty="data.data.value?.courses.length === 0"
    empty-title="The next chapter starts here"
    empty-description="Published courses appear here once your class and account are connected."
    @retry="load"
    ><div class="course-grid">
      <RouterLink
        v-for="course in data.data.value?.courses"
        :key="course.name"
        :to="`/learning/${course.name}`"
        class="course-card"
        ><div class="course-cover">
          <BookOpen :size="34" :stroke-width="1.4" /><span class="badge">{{
            course.class_name
          }}</span>
        </div>
        <div class="course-card-body">
          <span class="eyebrow">{{
            course.published ? `${course.lessons} LESSONS` : 'DRAFT COURSE'
          }}</span>
          <h2>{{ course.title }}</h2>
          <p>{{ course.short_introduction }}</p>
          <template v-if="course.progress !== null"
            ><div class="progress-track"><span :style="{ width: `${course.progress}%` }" /></div>
            <small>{{ course.progress }}% complete</small></template
          ><span class="text-link course-link"
            >{{ data.data.value?.can_create ? 'Open course' : 'Continue learning'
            }}<ArrowRight :size="16"
          /></span></div
      ></RouterLink></div
  ></RequestState>
</template>

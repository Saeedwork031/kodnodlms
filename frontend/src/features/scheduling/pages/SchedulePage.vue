<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { Plus } from 'lucide-vue-next';
import { command, newKey } from '@/shared/api/client';
import { useResource } from '@/shared/api/resource';
import { useSession } from '@/shared/auth/session';
import { schoolToday } from '@/shared/formatters';
import type { Lesson, ScheduleWorkspace } from '../types';
import LessonForm from '../components/LessonForm.vue';
import RescheduleForm from '../components/RescheduleForm.vue';
import PageHeading from '@/shared/ui/PageHeading.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import RequestState from '@/shared/ui/RequestState.vue';
const session = useSession();
const data = useResource<ScheduleWorkspace>();
const available = useResource<{
  teachers: { name: string; full_name: string }[];
  definition: string;
}>();
const start = ref(schoolToday());
const end = ref(schoolToday());
const showForm = ref(false);
const selected = ref<Lesson>();
const moving = ref<Lesson>();
const error = ref('');
const success = ref('');
const busy = ref(false);
const form = reactive({ state: 'Delivered', substitute: '', notes: '', idempotency_key: newKey() });
const grouped = computed(() => {
  const result: Record<string, Lesson[]> = {};
  for (const l of data.data.value?.lessons || []) (result[l.school_date] ||= []).push(l);
  return result;
});
async function load() {
  await data.load('scheduling.workspace', {
    campus: session.selected,
    starts_on: start.value,
    ends_on: end.value,
  });
}
async function saved() {
  showForm.value = false;
  success.value = 'Lessons saved. Everyone has a clear plan.';
  await load();
}
async function edit(lesson: Lesson) {
  selected.value = lesson;
  form.state = 'Delivered';
  form.substitute = '';
  form.notes = '';
  form.idempotency_key = newKey();
  if (session.manager && ['Planned', 'Substituted'].includes(lesson.state)) await loadAvailable();
}
async function loadAvailable() {
  if (selected.value)
    await available.load('scheduling.substitutes', {
      campus: session.selected,
      lesson: selected.value.name,
    });
}
async function moved() {
  moving.value = undefined;
  success.value = 'Lesson rescheduled.';
  await load();
}
async function update() {
  if (!selected.value) return;
  busy.value = true;
  error.value = '';
  try {
    await command('scheduling.update', {
      ...form,
      substitute: form.substitute || null,
      campus: session.selected,
      lesson: selected.value.name,
      expected_revision: selected.value.revision,
    });
    selected.value = undefined;
    success.value = 'Lesson record updated.';
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not update lesson.';
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="A school day, thoughtfully planned."
    description="See what’s next, keep track of what was taught."
    ><button v-if="session.manager" class="button primary" @click="showForm = !showForm">
      <Plus :size="17" />Schedule lessons
    </button></PageHeading
  ><NoticeBanner :message="error" kind="error" /><NoticeBanner
    :message="success"
    kind="success"
  /><LessonForm v-if="showForm" @saved="saved" @close="showForm = false" />
  <RescheduleForm
    v-if="moving"
    :key="moving.name"
    :lesson="moving"
    @saved="moved"
    @close="moving = undefined"
  />
  <div class="list-toolbar">
    <form class="date-range" @submit.prevent="load">
      <label>From<input v-model="start" type="date" required /></label
      ><label>To<input v-model="end" type="date" required /></label
      ><button class="button secondary">Show lessons</button>
    </form>
    <RouterLink v-if="session.manager" class="text-link" to="/academics">Academic setup</RouterLink>
  </div>
  <form v-if="selected" class="inline-form" @submit.prevent="update">
    <h2>{{ selected.course.split(' · ')[0] }} · {{ selected.class_name }}</h2>
    <div class="form-grid">
      <label
        >Lesson status<select v-model="form.state">
          <option>Delivered</option>
          <option>Missed</option>
          <option v-if="session.manager && ['Planned', 'Substituted'].includes(selected.state)">
            Substituted
          </option>
        </select></label
      ><label v-if="form.state === 'Substituted'"
        >Substitute teacher<select v-model="form.substitute" required>
          <option value="" disabled>Choose teacher</option>
          <option v-for="t in available.data.value?.teachers" :key="t.name" :value="t.name">
            {{ t.full_name }}
          </option>
        </select></label
      ><label
        >Teaching note / reason<input v-model="form.notes" required minlength="5" maxlength="1000"
      /></label>
    </div>
    <RequestState
      v-if="form.state === 'Substituted'"
      :loading="available.loading.value"
      :error="available.error.value"
      @retry="loadAvailable"
      ><p class="form-help">
        {{
          available.data.value?.teachers.length
            ? available.data.value.definition
            : 'No eligible teacher is available. Review class assignments, leave and timetable conflicts.'
        }}
      </p></RequestState
    >
    <div class="footer-actions">
      <button
        class="button primary"
        :disabled="
          busy || (form.state === 'Substituted' && (!form.substitute || available.loading.value))
        "
      >
        Save lesson record</button
      ><button class="button secondary" type="button" @click="selected = undefined">Cancel</button>
    </div>
  </form>
  <RequestState
    :loading="data.loading.value"
    :error="data.error.value"
    :empty="data.data.value?.lessons.length === 0"
    empty-title="A little room in the timetable"
    empty-description="Choose another date range or schedule the next lesson."
    @retry="load"
    ><section v-for="(lessons, date) in grouped" :key="date" class="section-panel profile-section">
      <div class="section-title-row">
        <h2>{{ date }}</h2>
        <span class="muted">{{ lessons.length }} lessons</span>
      </div>
      <article v-for="lesson in lessons" :key="lesson.name" class="lesson-row">
        <div class="lesson-time">
          <strong>{{ lesson.starts_at.slice(0, 5) }}</strong
          ><small>{{ lesson.ends_at.slice(0, 5) }}</small>
        </div>
        <div class="lesson-copy">
          <strong>{{ lesson.course.split(' · ')[0] }}</strong
          ><small
            >{{ lesson.class_name }} · {{ lesson.room.split(' · ')[0] }} ·
            {{ lesson.teacher_name }}</small
          >
          <p v-if="lesson.notes">{{ lesson.notes }}</p>
        </div>
        <span :class="['badge', lesson.state === 'Delivered' ? 'success' : 'pending']">{{
          lesson.state
        }}</span>
        <div class="lesson-actions">
          <button class="text-link" @click="edit(lesson)">Update</button
          ><button
            v-if="
              session.manager &&
              ['Planned', 'Substituted'].includes(lesson.state) &&
              lesson.school_date >= schoolToday(session.campus?.timezone)
            "
            class="text-link"
            @click="
              moving = lesson;
              selected = undefined;
            "
          >
            Reschedule</button
          ><RouterLink
            class="text-link"
            :to="{
              path: '/attendance',
              query: {
                class: lesson.school_class,
                date: lesson.school_date,
                kind: 'Period',
                slot: lesson.schedule,
              },
            }"
            >Attendance</RouterLink
          >
        </div>
      </article>
    </section></RequestState
  >
</template>

<script setup lang="ts">
import { onMounted, reactive } from 'vue';
import { useCommand } from '@/shared/api/useCommand';
import { useResource } from '@/shared/api/resource';
import { useSession } from '@/shared/auth/session';
import { schoolToday } from '@/shared/formatters';
import type { AcademicWorkspace } from '@/features/academics';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import type { Lesson } from '../types';
const props = defineProps<{ lesson: Lesson }>();
const emit = defineEmits<{ saved: []; close: [] }>();
const session = useSession();
const save = useCommand();
const choices = useResource<AcademicWorkspace>();
const form = reactive({
  teacher: props.lesson.substitute || props.lesson.teacher,
  room: props.lesson.room,
  school_date: props.lesson.school_date,
  starts_at: props.lesson.starts_at.padStart(8, '0'),
  ends_at: props.lesson.ends_at.padStart(8, '0'),
  reason: '',
});
async function load() {
  await choices.load('academics.workspace', { campus: session.selected });
}
async function submit() {
  const result = await save.send('scheduling.reschedule', {
    ...form,
    campus: session.selected,
    lesson: props.lesson.name,
    expected_revision: props.lesson.revision,
  });
  if (result) emit('saved');
}
onMounted(load);
</script>
<template>
  <form class="inline-form" @submit.prevent="submit">
    <div class="section-title-row">
      <h2>Reschedule {{ lesson.course.split(' · ')[0] }} · {{ lesson.class_name }}</h2>
      <button type="button" class="text-link" @click="emit('close')">Close</button>
    </div>
    <NoticeBanner :message="save.error.value" kind="error" /><RequestState
      :loading="choices.loading.value"
      :error="choices.error.value"
      @retry="load"
    >
      <div class="form-grid three">
        <label
          >New lesson date<input
            v-model="form.school_date"
            type="date"
            :min="schoolToday(session.campus?.timezone)"
            required
        /></label>
        <label>New start time<input v-model="form.starts_at" type="time" required /></label
        ><label>New end time<input v-model="form.ends_at" type="time" required /></label>
        <label
          >Assigned teacher<select v-model="form.teacher" required>
            <option v-for="t in choices.data.value?.teachers" :key="t.name" :value="t.name">
              {{ t.full_name }}
            </option>
          </select></label
        >
        <label
          >New classroom<select v-model="form.room" required>
            <option v-for="r in choices.data.value?.rooms" :key="r.name" :value="r.name">
              {{ r.room_name.split(' · ')[0] }}
            </option>
          </select></label
        >
        <label
          >Rescheduling reason<input v-model="form.reason" required minlength="5" maxlength="500"
        /></label>
      </div>
      <p class="form-help">
        The school checks teacher, class and room conflicts again when you save. Completed lectures
        and submitted period attendance retain their original schedule.
      </p>
      <button class="button primary" :disabled="save.busy.value || choices.loading.value">
        Save new schedule
      </button>
    </RequestState>
  </form>
</template>

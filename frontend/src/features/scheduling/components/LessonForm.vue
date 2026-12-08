<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { command, newKey } from '@/shared/api/client';
import { useResource } from '@/shared/api/resource';
import { useSession } from '@/shared/auth/session';
import { schoolToday } from '@/shared/formatters';
import type { AcademicWorkspace } from '@/features/academics';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import RequestState from '@/shared/ui/RequestState.vue';
const emit = defineEmits<{ saved: []; close: [] }>();
const session = useSession();
const masters = useResource<AcademicWorkspace>();
const busy = ref(false);
const error = ref('');
const form = reactive({
  school_class: '',
  teacher: '',
  course: '',
  room: '',
  school_date: schoolToday(),
  starts_at: '09:00',
  ends_at: '10:00',
  repeat_weeks: 1,
  idempotency_key: newKey(),
});
async function load() {
  await masters.load('academics.workspace', { campus: session.selected });
}
async function save() {
  busy.value = true;
  error.value = '';
  try {
    await command('scheduling.create', { ...form, campus: session.selected });
    emit('saved');
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not schedule lesson.';
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>
<template>
  <form class="inline-form" @submit.prevent="save">
    <div class="section-title-row">
      <h2>Make room for learning</h2>
      <button class="text-link" type="button" @click="emit('close')">Close</button>
    </div>
    <NoticeBanner :message="error" kind="error" /><RequestState
      :loading="masters.loading.value"
      :error="masters.error.value"
      @retry="load"
      ><template v-if="masters.data.value"
        ><div class="form-grid three">
          <label
            >Class<select v-model="form.school_class" required>
              <option value="" disabled>Choose class</option>
              <option v-for="c in masters.data.value.classes" :key="c.name" :value="c.name">
                {{ c.class_name }}
              </option>
            </select></label
          ><label
            >Teacher<select v-model="form.teacher" required>
              <option value="" disabled>Choose teacher</option>
              <option v-for="t in masters.data.value.teachers" :key="t.name" :value="t.name">
                {{ t.full_name }}
              </option>
            </select></label
          ><label
            >Subject<select v-model="form.course" required>
              <option value="" disabled>Choose subject</option>
              <option v-for="c in masters.data.value.courses" :key="c.name" :value="c.name">
                {{ c.course_name.split(' · ')[0] }}
              </option>
            </select></label
          ><label
            >Room<select v-model="form.room" required>
              <option value="" disabled>Choose room</option>
              <option v-for="r in masters.data.value.rooms" :key="r.name" :value="r.name">
                {{ r.room_name.split(' · ')[0] }} · {{ r.seating_capacity }} seats
              </option>
            </select></label
          ><label>First lesson<input v-model="form.school_date" type="date" required /></label
          ><label
            >Repeat weekly for<input
              v-model.number="form.repeat_weeks"
              type="number"
              required
              min="1"
              max="16" /></label
          ><label>Starts at<input v-model="form.starts_at" type="time" required /></label
          ><label>Ends at<input v-model="form.ends_at" type="time" required /></label>
        </div>
        <p class="form-help">
          Every date is checked before any lesson is saved. A holiday or booking conflict stops the
          whole batch.
        </p>
        <div class="footer-actions">
          <button class="button primary" :disabled="busy">
            {{ busy ? 'Checking and saving…' : 'Save timetable' }}</button
          ><RouterLink class="text-link" to="/academics"
            >Manage subjects, rooms & teachers</RouterLink
          >
        </div></template
      ></RequestState
    >
  </form>
</template>

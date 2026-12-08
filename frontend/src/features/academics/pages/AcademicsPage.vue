<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { command, newKey } from '@/shared/api/client';
import { useResource } from '@/shared/api/resource';
import { useSession } from '@/shared/auth/session';
import { schoolToday } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import type { AcademicWorkspace } from '../index';
import SessionCalendar from '../components/SessionCalendar.vue';
const session = useSession();
const workspace = useResource<AcademicWorkspace>();
const busy = ref(false);
const error = ref('');
const success = ref('');
const master = reactive({ kind: 'Course', title: '', capacity: 40, idempotency_key: newKey() });
const assignment = reactive({
  school_class: '',
  teacher: '',
  starts_on: schoolToday(),
  ends_on: '',
  idempotency_key: newKey(),
});
async function load() {
  await workspace.load('academics.workspace', { campus: session.selected });
}
async function saveMaster() {
  busy.value = true;
  error.value = '';
  try {
    await command('academics.master', { ...master, campus: session.selected });
    master.title = '';
    master.idempotency_key = newKey();
    success.value = 'Academic record saved.';
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not save.';
  } finally {
    busy.value = false;
  }
}
async function assign() {
  busy.value = true;
  error.value = '';
  try {
    await command('academics.assign_teacher', {
      ...assignment,
      ends_on: assignment.ends_on || null,
      campus: session.selected,
    });
    assignment.idempotency_key = newKey();
    success.value = 'Teacher assigned for the selected dates.';
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not assign teacher.';
  } finally {
    busy.value = false;
  }
}
const label = (name: string, kind: 'class' | 'teacher') =>
  kind === 'class'
    ? workspace.data.value?.classes.find((c) => c.name === name)?.class_name
    : workspace.data.value?.teachers.find((t) => t.name === name)?.full_name;
onMounted(load);
</script>
<template>
  <PageHeading
    title="A place for every lesson."
    description="Your subjects, teaching spaces, and class assignments."
    ><RouterLink class="button secondary" to="/timetable">Open timetable</RouterLink></PageHeading
  >
  <NoticeBanner :message="error" kind="error" /><NoticeBanner :message="success" kind="success" />
  <RequestState :loading="workspace.loading.value" :error="workspace.error.value" @retry="load"
    ><template v-if="workspace.data.value">
      <div class="section-panel profile-details">
        <div>
          <p class="eyebrow">ACADEMIC SESSION</p>
          <strong>{{ workspace.data.value.calendar.academic_year }}</strong>
        </div>
        <div>
          <p class="eyebrow">SCHOOL CALENDAR</p>
          <strong>{{ workspace.data.value.calendar.holiday_list }}</strong>
        </div>
      </div>
      <SessionCalendar :workspace="workspace.data.value" @saved="load" />
      <form v-if="workspace.data.value.can_manage" class="inline-form" @submit.prevent="saveMaster">
        <h2>Add a subject or room</h2>
        <div class="form-grid three">
          <label
            >Record type<select v-model="master.kind">
              <option value="Course">Subject</option>
              <option value="Room">Room</option>
            </select></label
          ><label
            >Name<input
              v-model="master.title"
              required
              minlength="2"
              maxlength="80"
              :placeholder="master.kind === 'Course' ? 'Mathematics' : 'Room 101'" /></label
          ><label v-if="master.kind === 'Room'"
            >Seats<input v-model.number="master.capacity" type="number" required min="1" max="1000"
          /></label>
        </div>
        <button class="button primary" :disabled="busy">Save record</button>
      </form>
      <div class="form-grid">
        <section class="section-panel profile-section">
          <h2>Subjects</h2>
          <p v-for="course in workspace.data.value.courses" :key="course.name" class="record-line">
            {{ course.course_name.split(' · ')[0] }}
          </p>
          <p v-if="!workspace.data.value.courses.length" class="form-help">
            Add the subjects taught in this campus.
          </p>
        </section>
        <section class="section-panel profile-section">
          <h2>Rooms</h2>
          <p v-for="room in workspace.data.value.rooms" :key="room.name" class="record-line">
            {{ room.room_name.split(' · ')[0]
            }}<span class="muted">{{ room.seating_capacity }} seats</span>
          </p>
          <p v-if="!workspace.data.value.rooms.length" class="form-help">
            Add teaching spaces with their seating capacity.
          </p>
        </section>
      </div>
      <form v-if="workspace.data.value.can_manage" class="inline-form" @submit.prevent="assign">
        <h2>Connect a teacher to a class</h2>
        <div class="form-grid">
          <label
            >Class<select v-model="assignment.school_class" required>
              <option value="" disabled>Choose class</option>
              <option v-for="c in workspace.data.value.classes" :key="c.name" :value="c.name">
                {{ c.class_name }} · {{ c.academic_year }}
              </option>
            </select></label
          ><label
            >Teacher<select v-model="assignment.teacher" required>
              <option value="" disabled>Choose teacher</option>
              <option v-for="t in workspace.data.value.teachers" :key="t.name" :value="t.name">
                {{ t.full_name }}
              </option>
            </select></label
          ><label>Starts on<input v-model="assignment.starts_on" type="date" required /></label
          ><label>Ends on<input v-model="assignment.ends_on" type="date" /></label>
        </div>
        <p v-if="!workspace.data.value.teachers.length" class="form-help">
          Add a teacher in Access & people before assigning classes.
        </p>
        <button class="button primary" :disabled="busy || !workspace.data.value.teachers.length">
          Save assignment
        </button>
      </form>
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Class</th>
              <th>Teacher</th>
              <th>From</th>
              <th>Until</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="a in workspace.data.value.assignments" :key="a.name">
              <td>{{ label(a.school_class, 'class') }}</td>
              <td>{{ label(a.teacher, 'teacher') }}</td>
              <td>{{ a.start_date }}</td>
              <td>{{ a.end_date || 'Session end' }}</td>
            </tr>
            <tr v-if="!workspace.data.value.assignments.length">
              <td colspan="4" class="table-empty">No teaching assignments yet.</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template></RequestState
  >
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { Plus, Search, ArrowRight } from 'lucide-vue-next';
import { RouterLink, useRoute } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { command, newKey } from '@/shared/api/client';
import type { SchoolClass, RosterRow } from '@/shared/contracts';
import { initials, schoolToday } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { AcademicWorkspace } from '@/features/academics';
const session = useSession();
const route = useRoute();
const canAdd = computed(
  () =>
    !session.state.support_read_only &&
    session.campus?.roles.some((r) =>
      ['Owner', 'Principal', 'Coordinator', 'Admissions'].includes(r),
    ),
);
const classes = useResource<SchoolClass[]>();
const academics = useResource<AcademicWorkspace>();
const roster = useResource<RosterRow[]>();
const selected = ref('');
const search = ref('');
const rosterDate = ref(String(route.query.date || schoolToday()));
const newStudent = computed(() => roster.data.value?.find((s) => s.student === route.query.added));
const showClass = ref(false);
const busy = ref(false);
const error = ref('');
const form = reactive({
  class_name: '',
  program: '',
  capacity: 40,
  academic_year: session.campus?.academic_year || '',
  idempotency_key: newKey(),
});
async function toggleClass() {
  showClass.value = !showClass.value;
  if (showClass.value) await academics.load('academics.workspace', { campus: session.selected });
}
const filtered = computed(
  () =>
    roster.data.value?.filter((s) =>
      `${s.student_name} ${s.student}`.toLowerCase().includes(search.value.toLowerCase()),
    ) || [],
);
async function loadRoster() {
  if (selected.value)
    await roster.load('school.roster', {
      campus: session.selected,
      school_class: selected.value,
      school_date: rosterDate.value,
    });
}
async function load() {
  const result = await classes.load('school.classes', { campus: session.selected });
  selected.value =
    result?.find((c) => c.name === (selected.value || route.query.class))?.name ||
    result?.[0]?.name ||
    '';
  await loadRoster();
}
async function addClass() {
  busy.value = true;
  error.value = '';
  try {
    const result = await command<{ school_class: string }>('onboarding.school_class', {
      ...form,
      campus: session.selected,
    });
    selected.value = result.school_class;
    showClass.value = false;
    form.idempotency_key = newKey();
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not add class.';
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>
<template>
  <PageHeading title="Students" description="Choose a class to see its students or add someone new."
    ><RouterLink
      v-if="canAdd"
      class="button primary"
      :to="{ path: '/students/new', query: selected ? { class: selected } : {} }"
      ><Plus :size="18" />Add student</RouterLink
    ><RouterLink v-if="canAdd" class="button secondary" to="/students/admissions"
      >Admissions &amp; approvals</RouterLink
    ><button
      v-if="session.manager && !session.state.support_read_only"
      class="button secondary"
      @click="toggleClass"
    >
      <Plus :size="18" />Add class
    </button></PageHeading
  ><NoticeBanner :message="error" kind="error" />
  <NoticeBanner
    v-if="newStudent"
    :message="`${newStudent.student_name} is enrolled in this class. You can take attendance from their joining date.`"
    kind="success"
  />
  <form v-if="showClass" class="inline-form" @submit.prevent="addClass">
    <h2>A new place to learn</h2>
    <div class="form-grid three">
      <label
        >Class academic session<select v-model="form.academic_year" required>
          <option
            v-for="s in academics.data.value?.sessions"
            :key="s.name"
            :value="s.academic_year"
          >
            {{ s.academic_year }}
          </option>
        </select></label
      >
      <label
        >Class & section<input v-model="form.class_name" placeholder="Grade 8 A" required /></label
      ><label>Grade / program<input v-model="form.program" placeholder="Grade 8" required /></label
      ><label
        >Capacity<input v-model="form.capacity" type="number" min="1" max="200" required
      /></label>
    </div>
    <button class="button primary" :disabled="busy">{{ busy ? 'Saving…' : 'Save class' }}</button>
  </form>
  <RequestState
    :loading="classes.loading.value"
    :error="classes.error.value"
    :empty="classes.data.value?.length === 0"
    empty-title="Your student register starts here"
    empty-description="Add your first class to create a home for your students."
    @retry="load"
    ><div class="register-toolbar">
      <label
        >CLASS & SECTION<select v-model="selected" @change="loadRoster">
          <option v-for="c in classes.data.value" :key="c.name" :value="c.name">
            {{ c.class_name }} · {{ c.academic_year }}
          </option>
        </select></label
      ><label
        >STUDENTS ENROLLED ON<input
          v-model="rosterDate"
          type="date"
          required
          @change="loadRoster" /></label
      ><label class="search-input"
        ><Search :size="17" /><input
          v-model="search"
          placeholder="Find a student…"
          aria-label="Find a student"
      /></label>
    </div>
    <RequestState
      :loading="roster.loading.value"
      :error="roster.error.value"
      :empty="!filtered.length"
      :empty-title="search ? 'No matching students' : 'No students enrolled in this class yet'"
      :empty-description="
        search
          ? 'Try a different name or clear the search.'
          : 'Add a student to this class, or finish a pending admission. Students appear here after enrollment, from their joining date.'
      "
      @retry="loadRoster"
      ><template #action
        ><div v-if="canAdd && !search" class="empty-class-actions">
          <RouterLink
            class="button primary"
            :to="{ path: '/students/new', query: { class: selected } }"
            >Add student to this class</RouterLink
          ><RouterLink class="button secondary" to="/students/admissions"
            >Review pending admissions</RouterLink
          >
        </div></template
      >
      <section class="section-panel student-list">
        <div class="list-heading">
          <span>STUDENT</span><span>ADMISSION ID</span><span>ROLL</span>
        </div>
        <div v-for="s in filtered" :key="s.student" class="student-list-row">
          <div class="student-cell">
            <span class="avatar student-avatar">{{ initials(s.student_name) }}</span
            ><RouterLink class="student-name-link" :to="`/students/${s.student}`">{{
              s.student_name
            }}</RouterLink>
          </div>
          <span class="muted">{{ s.student }}</span
          ><span>{{ s.roll_number }}</span>
        </div>
      </section>
      <p class="form-help">{{ filtered.length }} students in this view</p></RequestState
    ><RouterLink
      v-if="selected && roster.data.value?.length"
      class="text-link next-action"
      :to="{ path: '/attendance', query: { class: selected, date: rosterDate } }"
      >Take this class’s attendance<ArrowRight :size="16" /></RouterLink
  ></RequestState>
</template>
<style scoped>
.empty-class-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
  margin-top: 16px;
}
.register-toolbar {
  flex-wrap: wrap;
  gap: 20px;
}
</style>

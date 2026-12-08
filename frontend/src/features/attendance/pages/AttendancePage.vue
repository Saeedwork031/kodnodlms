<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch, nextTick } from 'vue';
import { useRoute, RouterLink } from 'vue-router';
import { gsap } from 'gsap';
import { CalendarDays, Check, CircleHelp, ClipboardCheck, RotateCcw } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { newKey } from '@/shared/api/client';
import { initials, schoolToday } from '@/shared/formatters';
import type { SchoolClass, Register, RegisterRow } from '@/shared/contracts';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import AttendanceChoice from '../components/AttendanceChoice.vue';
import { submitRegister } from '../api';

const session = useSession();
const route = useRoute();
const classes = useResource<SchoolClass[]>();
const register = useResource<Register>();
const registerKind = ref<'Daily' | 'Period' | 'Exam'>(
  route.query.kind === 'Period' ? 'Period' : route.query.kind === 'Exam' ? 'Exam' : 'Daily',
);
const slot = ref(String(route.query.slot || 'daily'));
const selectedClass = ref('');
const day = ref(String(route.query.date || schoolToday(session.campus?.timezone)));
const rows = ref<RegisterRow[]>([]);
const saving = ref(false);
const error = ref('');
const success = ref('');
const correction = ref('');
const editing = ref(false);
const resultEl = ref<HTMLElement>();
let key = newKey();
let tween: gsap.core.Tween | undefined;
const classLabel = computed(
  () => classes.data.value?.find((c) => c.name === selectedClass.value)?.class_name || 'Class',
);
const present = computed(
  () => rows.value.filter((r) => ['Present', 'Late'].includes(r.attendance)).length,
);
const absent = computed(() => rows.value.length - present.value);
const saved = computed(() => register.data.value?.state === 'Submitted');
const disabled = computed(() => saving.value || (saved.value && !editing.value));
watch(
  rows,
  () => {
    if (!disabled.value && register.data.value) {
      session.dirty = JSON.stringify(rows.value) !== JSON.stringify(register.data.value.entries);
      success.value = '';
    }
  },
  { deep: true },
);
async function loadRegister() {
  if (!selectedClass.value) return;
  error.value = '';
  success.value = '';
  editing.value = false;
  correction.value = '';
  session.dirty = false;
  key = newKey();
  const result = await register.load('attendance.register', {
    campus: session.selected,
    school_class: selectedClass.value,
    school_date: day.value,
    register_kind: registerKind.value,
    slot: slot.value,
  });
  if (result) rows.value = result.entries.map((row) => ({ ...row }));
}
async function loadClasses() {
  const result = await classes.load('school.classes', { campus: session.selected });
  selectedClass.value =
    result?.find((c) => c.name === route.query.class)?.name || result?.[0]?.name || '';
  await loadRegister();
}
function changeFilter(event: Event, target: 'class' | 'date') {
  const el = event.target as HTMLInputElement;
  if (session.dirty && !window.confirm('Change register and leave your unsaved changes?')) {
    el.value = target === 'class' ? selectedClass.value : day.value;
    return;
  }
  if (target === 'class') selectedClass.value = el.value;
  else day.value = el.value;
  registerKind.value = 'Daily';
  slot.value = 'daily';
  void loadRegister();
}
function resetDraft() {
  if (register.data.value) rows.value = register.data.value.entries.map((row) => ({ ...row }));
  session.dirty = false;
  key = newKey();
  error.value = '';
}
async function save() {
  if (!register.data.value) return;
  saving.value = true;
  error.value = '';
  try {
    const result = await submitRegister({
      campus: session.selected,
      school_class: selectedClass.value,
      school_date: day.value,
      register_kind: registerKind.value,
      slot: slot.value,
      course_schedule: registerKind.value === 'Period' ? slot.value : undefined,
      idempotency_key: key,
      expected_revision: register.data.value.revision,
      correction_reason: correction.value || undefined,
      entries: rows.value.map(({ student, attendance }) => ({ student, attendance })),
    });
    register.data.value = result;
    rows.value = result.entries.map((row) => ({ ...row }));
    session.dirty = false;
    editing.value = false;
    key = newKey();
    success.value = `${classLabel.value} saved · ${result.totals?.present} present, ${result.totals?.absent} absent`;
    await session.bootstrap();
    await nextTick();
    if (resultEl.value && !matchMedia('(prefers-reduced-motion: reduce)').matches)
      tween = gsap.fromTo(
        resultEl.value,
        { opacity: 0, y: 4 },
        { opacity: 1, y: 0, duration: 0.2 },
      );
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not save this register.';
  } finally {
    saving.value = false;
  }
}
const beforeUnload = (e: BeforeUnloadEvent) => {
  if (session.dirty) e.preventDefault();
};
onMounted(() => {
  void loadClasses();
  window.addEventListener('beforeunload', beforeUnload);
});
onUnmounted(() => {
  window.removeEventListener('beforeunload', beforeUnload);
  tween?.kill();
});
</script>
<template>
  <PageHeading title="Take today’s attendance" description="A clear start to every school day."
    ><span class="heading-note"
      ><CalendarDays :size="16" />{{ registerKind }} register</span
    ></PageHeading
  >
  <RequestState
    :loading="classes.loading.value"
    :error="classes.error.value"
    :empty="classes.data.value?.length === 0"
    empty-title="Your first class is waiting"
    empty-description="Add a class and students to start taking attendance."
    @retry="loadClasses"
    ><template #action
      ><RouterLink class="button primary" to="/students">Add a class</RouterLink></template
    >
    <div class="register-toolbar">
      <div class="filter-pair">
        <label
          >CLASS & SECTION<select :value="selectedClass" @change="changeFilter($event, 'class')">
            <option v-for="c in classes.data.value" :key="c.name" :value="c.name">
              {{ c.class_name }}
            </option>
          </select></label
        ><label
          >SCHOOL DATE<input
            :value="day"
            type="date"
            :max="schoolToday(session.campus?.timezone)"
            @change="changeFilter($event, 'date')"
        /></label>
      </div>
      <p class="muted">{{ rows.length }} students in this class</p>
    </div>
    <RequestState
      :loading="register.loading.value"
      :error="register.error.value"
      :empty="rows.length === 0"
      empty-title="Enroll a student before taking attendance"
      empty-description="This class has no enrolled students on the selected date. Add a student or approve a pending admission, then return to this register."
      @retry="loadRegister"
    >
      <template #action
        ><div class="empty-attendance-actions">
          <RouterLink
            v-if="
              !session.state.support_read_only &&
              session.campus?.roles.some((r) =>
                ['Owner', 'Principal', 'Coordinator', 'Admissions'].includes(r),
              )
            "
            class="button primary"
            :to="{ path: '/students/new', query: { class: selectedClass } }"
            >Add student</RouterLink
          ><RouterLink
            class="button secondary"
            :to="{ path: '/students', query: { class: selectedClass, date: day } }"
            >Open class student list</RouterLink
          >
        </div></template
      >
      <div ref="resultEl"><NoticeBanner :message="success" kind="success" /></div>
      <NoticeBanner :message="error" kind="error"
        ><button v-if="error.includes('Reload')" class="text-link" @click="loadRegister">
          Reload register
        </button></NoticeBanner
      >
      <div :class="['register-status', { submitted: saved && !editing }]">
        <span class="status-icon"
          ><ClipboardCheck v-if="saved && !editing" :size="18" /><span v-else class="draft-dot"
        /></span>
        <div>
          <strong>{{
            saved && !editing
              ? 'Saved register'
              : editing
              ? 'Correcting saved register'
              : 'Draft register'
          }}</strong
          ><span>{{
            saved && !editing
              ? 'This register is included in your school’s attendance.'
              : 'Changes are counted only after you save.'
          }}</span>
        </div>
        <span class="status-pill">{{ saved && !editing ? 'Saved' : 'Not saved yet' }}</span>
      </div>
      <section class="register-surface" aria-label="Class attendance">
        <div class="register-table">
          <div class="register-head">
            <span>ROLL</span><span>STUDENT</span><span>ATTENDANCE</span>
          </div>
          <div
            v-for="row in rows"
            :key="row.student"
            :class="['register-row', { 'absent-row': row.attendance.startsWith('Absent') }]"
          >
            <span class="roll">{{ String(row.roll_number).padStart(2, '0') }}</span>
            <div class="student-cell">
              <span class="avatar student-avatar">{{ initials(row.student_name) }}</span>
              <div>
                <strong>{{ row.student_name }}</strong
                ><small>{{ row.student }}</small>
              </div>
            </div>
            <AttendanceChoice
              v-model="row.attendance"
              :student-name="row.student_name"
              :disabled="disabled"
            />
          </div>
        </div>
        <div class="register-footer">
          <div class="register-counts">
            <span class="green-dot" /><strong>{{ present }} present</strong
            ><span class="tiny-divider">·</span><span class="red-dot" /><strong
              >{{ absent }} absent</strong
            ><span v-if="!saved || editing" class="draft-label">Draft totals</span>
          </div>
          <div class="footer-actions">
            <template v-if="!saved || editing"
              ><button class="button quiet" :disabled="saving" @click="resetDraft">
                <RotateCcw :size="15" />Reset draft</button
              ><button
                class="button primary"
                :disabled="saving || !rows.length || (editing && correction.trim().length < 5)"
                @click="save"
              >
                <Check :size="17" />{{ saving ? 'Saving register…' : 'Save register' }}
              </button></template
            ><button
              v-else-if="register.data.value?.can_correct"
              class="button secondary"
              @click="
                editing = true;
                key = newKey();
              "
            >
              Correct register
            </button>
          </div>
        </div>
      </section>
      <label v-if="editing" class="correction-field"
        >Reason for correction<textarea
          v-model="correction"
          rows="2"
          minlength="5"
          maxlength="500"
          placeholder="Explain the change for your school’s audit history."
        />
      </label>
      <p class="register-help">
        <CircleHelp :size="15" />Late students count as present. Excused and unexcused absences are
        recorded separately.
      </p>
      <RouterLink class="text-link next-action" to="/attendance/monthly"
        >Monthly attendance report →</RouterLink
      >
      <RouterLink v-if="saved" class="text-link next-action" to="/"
        >See your school’s registers <span aria-hidden="true">→</span></RouterLink
      >
    </RequestState>
  </RequestState>
</template>
<style scoped>
.empty-attendance-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
  margin-top: 16px;
}
</style>

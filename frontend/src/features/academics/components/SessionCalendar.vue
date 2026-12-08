<script setup lang="ts">
import { reactive, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import { schoolToday } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import type { AcademicWorkspace } from '../index';
const props = defineProps<{ workspace: AcademicWorkspace }>();
const emit = defineEmits<{ saved: [] }>();
const session = useSession();
const save = useCommand();
const success = ref('');
const mode = ref('');
const year = reactive({
  academic_year: '',
  starts_on: '',
  ends_on: '',
  working_days: [0, 1, 2, 3, 4],
  reason: '',
});
const term = reactive({
  academic_year: props.workspace.calendar.academic_year,
  title: '',
  starts_on: '',
  ends_on: '',
});
const holiday = reactive({
  academic_year: props.workspace.calendar.academic_year,
  school_date: '',
  is_holiday: true,
  reason: '',
});
const weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
async function send(kind: 'session' | 'term' | 'holiday') {
  const payload = kind === 'session' ? year : kind === 'term' ? term : holiday;
  const method =
    kind === 'session' ? 'create_session' : kind === 'term' ? 'create_term' : 'change_holiday';
  const result = await save.send(`academics.${method}`, { ...payload, campus: session.selected });
  if (result) {
    success.value = 'Academic calendar saved.';
    mode.value = '';
    emit('saved');
  }
}
async function activate(academic_year: string) {
  const result = await save.send('academics.activate_session', {
    campus: session.selected,
    academic_year,
    reason: 'Reviewed current academic session in campus setup',
  });
  if (result) {
    success.value = 'Current session updated.';
    await session.bootstrap();
    emit('saved');
  }
}
const workingLabel = (value: string) =>
  (JSON.parse(value) as number[]).map((day) => weekdays[day]).join(', ');
</script>
<template>
  <section class="section-panel profile-section">
    <div class="section-title-row">
      <h2>Sessions and calendars</h2>
      <div class="footer-actions">
        <button
          v-if="workspace.can_approve_session"
          class="button secondary"
          @click="mode = mode === 'session' ? '' : 'session'"
        >
          New academic session
        </button>
        <button
          v-if="workspace.can_manage"
          class="button secondary"
          @click="mode = mode === 'term' ? '' : 'term'"
        >
          Add term
        </button>
        <button
          v-if="workspace.can_manage"
          class="button secondary"
          @click="mode = mode === 'holiday' ? '' : 'holiday'"
        >
          Change a future school day
        </button>
      </div>
    </div>
    <NoticeBanner :message="save.error.value" kind="error" /><NoticeBanner
      :message="success"
      kind="success"
    />
    <form v-if="mode === 'session'" class="inline-form" @submit.prevent="send('session')">
      <h3>Prepare the next session</h3>
      <div class="form-grid">
        <label
          >Session name<input
            v-model="year.academic_year"
            required
            minlength="4"
            maxlength="30"
            placeholder="2027–2028"
        /></label>
        <label>Session starts<input v-model="year.starts_on" type="date" required /></label>
        <label>Session ends<input v-model="year.ends_on" type="date" required /></label>
        <label
          >Session approval reason<input
            v-model="year.reason"
            required
            minlength="5"
            maxlength="500"
        /></label>
      </div>
      <fieldset>
        <legend>Working weekdays</legend>
        <label v-for="(label, index) in weekdays" :key="label" class="check-label"
          ><input v-model="year.working_days" type="checkbox" :value="index" />{{ label }}</label
        >
      </fieldset>
      <p class="form-help">
        Each campus session keeps its own calendar. Create future classes using this session;
        promote students from their profile after releasing the approved promotion result.
      </p>
      <button class="button primary" :disabled="save.busy.value || !year.working_days.length">
        Approve academic session
      </button>
    </form>
    <form v-if="mode === 'term'" class="inline-form" @submit.prevent="send('term')">
      <h3>Add an academic term</h3>
      <div class="form-grid">
        <label
          >Term session<select v-model="term.academic_year" required>
            <option v-for="s in workspace.sessions" :key="s.name" :value="s.academic_year">
              {{ s.academic_year }}
            </option>
          </select></label
        >
        <label>Term name<input v-model="term.title" required minlength="2" maxlength="60" /></label>
        <label>Term starts<input v-model="term.starts_on" type="date" required /></label>
        <label>Term ends<input v-model="term.ends_on" type="date" required /></label>
      </div>
      <button class="button primary" :disabled="save.busy.value">Save academic term</button>
    </form>
    <form v-if="mode === 'holiday'" class="inline-form" @submit.prevent="send('holiday')">
      <h3>Review a future school day</h3>
      <div class="form-grid">
        <label
          >Calendar session<select v-model="holiday.academic_year" required>
            <option v-for="s in workspace.sessions" :key="s.name" :value="s.academic_year">
              {{ s.academic_year }}
            </option>
          </select></label
        >
        <label
          >Calendar date<input
            v-model="holiday.school_date"
            type="date"
            :min="schoolToday(session.campus?.timezone)"
            required
        /></label>
        <label
          >Day type<select v-model="holiday.is_holiday">
            <option :value="true">Holiday</option>
            <option :value="false">School day</option>
          </select></label
        >
        <label
          >Calendar change reason<input
            v-model="holiday.reason"
            required
            minlength="5"
            maxlength="140"
        /></label>
      </div>
      <p class="form-help">
        Past dates retain their calendar. Existing lessons, exams and posted transport/payroll
        commitments must be resolved first.
      </p>
      <button class="button primary" :disabled="save.busy.value">Save calendar change</button>
    </form>
    <div class="data-table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Session</th>
            <th>Dates</th>
            <th>Working days</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in workspace.sessions" :key="s.name">
            <td>{{ s.academic_year }}</td>
            <td>{{ s.starts_on }} → {{ s.ends_on }}</td>
            <td>{{ workingLabel(s.working_days) }}</td>
            <td>
              <span
                v-if="s.academic_year === workspace.calendar.academic_year"
                class="badge success"
                >Current</span
              >
              <button
                v-else-if="
                  workspace.can_approve_session &&
                  s.starts_on <= schoolToday(session.campus?.timezone) &&
                  s.ends_on >= schoolToday(session.campus?.timezone)
                "
                class="text-link"
                :disabled="save.busy.value"
                @click="activate(s.academic_year)"
              >
                Make current
              </button>
              <span v-else>{{
                s.starts_on > schoolToday(session.campus?.timezone) ? 'Upcoming' : 'Historical'
              }}</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <h3>Academic terms</h3>
    <p v-if="!workspace.terms.length" class="form-help">
      No terms configured. Your academic sessions remain available.
    </p>
    <p v-for="t in workspace.terms" :key="t.name" class="record-line">
      {{ t.term_name.split(' · ')[0] }} · {{ t.academic_year
      }}<span>{{ t.term_start_date }} → {{ t.term_end_date }}</span>
    </p>
    <h3>Calendar changes</h3>
    <p v-if="!workspace.calendar_events.length" class="form-help">
      The approved weekly calendar has no exceptions.
    </p>
    <p v-for="change in workspace.calendar_events" :key="change.name" class="record-line">
      {{ change.school_date }} · {{ change.is_holiday ? 'Holiday' : 'School day'
      }}<span>{{ change.reason }}</span>
    </p>
  </section>
</template>

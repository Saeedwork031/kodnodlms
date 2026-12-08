<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { ReleasedResult, type ReportCard } from '@/features/assessments';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
interface Child {
  name: string;
  student_name: string;
  class_name: string;
}
interface Dashboard {
  transport: {
    assignment: string;
    route: string;
    route_code: string;
    stop: string;
    pickup_time: string;
    from_date: string;
    to_date: string;
    vehicles: string[];
    state: string;
  }[];
  student_name: string;
  class_name: string;
  outstanding: string;
  attendance_period: string;
  can_learn: boolean;
  results_enabled: boolean;
  results: ReportCard[];
  assignments_enabled: boolean;
  homework: {
    name: string;
    title: string;
    due_at: string;
    submission: { state: string; score: number; max_score: number; late: number } | null;
  }[];
  invoices: {
    name: string;
    grand_total: number;
    outstanding_amount: number;
    due_date: string;
    status: string;
  }[];
  receipts: { name: string; paid_amount: number; posting_date: string }[];
  attendance: { school_date: string; attendance: string }[];
  courses: { name: string; title: string; progress: number }[];
  timetable: {
    school_date: string;
    starts_at: string;
    ends_at: string;
    course: string;
    room: string;
    state: string;
  }[];
}
const session = useSession();
const children = useResource<Child[]>();
const data = useResource<Dashboard>();
const selected = ref('');
async function loadChild() {
  data.reset();
  if (selected.value)
    await data.load('portals.dashboard', { campus: session.selected, student: selected.value });
}
async function load() {
  const result = await children.load('portals.children', { campus: session.selected });
  selected.value = result?.[0]?.name || '';
  await loadChild();
}
onMounted(load);
</script>
<template>
  <PageHeading
    :title="
      data.data.value
        ? `${data.data.value.student_name}’s school day.`
        : 'Your family’s school day.'
    "
    description="Learning, attendance, and the details that help you stay connected."
  /><RequestState
    :loading="children.loading.value"
    :error="children.error.value"
    :empty="children.data.value?.length === 0"
    empty-title="Your school connection is being checked"
    empty-description="Ask the school to verify your student or guardian relationship. No student records are visible until it is approved."
    @retry="load"
    ><div class="list-toolbar">
      <label class="compact-filter"
        >Student<select v-model="selected" @change="loadChild">
          <option v-for="child in children.data.value" :key="child.name" :value="child.name">
            {{ child.student_name }} · {{ child.class_name }}
          </option>
        </select></label
      >
    </div>
    <RequestState :loading="data.loading.value" :error="data.error.value" @retry="loadChild"
      ><template v-if="data.data.value"
        ><div class="finance-summary">
          <div>
            <p class="eyebrow">SCHOOL FEES STILL DUE</p>
            <strong>{{ money(data.data.value.outstanding) }}</strong
            ><small>{{ data.data.value.class_name }} · {{ session.campus?.campus_name }}</small>
          </div>
          <RouterLink v-if="data.data.value.can_learn" class="button primary" to="/learning"
            >Continue learning</RouterLink
          >
        </div>
        <div class="form-grid">
          <section class="section-panel profile-section">
            <h2>School transport</h2>
            <article
              v-for="trip in data.data.value.transport"
              :key="trip.assignment"
              class="portal-course"
            >
              <strong>{{ trip.route }} · {{ trip.state }}</strong>
              <p>{{ trip.stop }} · Pickup {{ trip.pickup_time }}</p>
              <small
                >{{ trip.from_date }} to {{ trip.to_date }} ·
                {{
                  trip.vehicles.length
                    ? trip.vehicles.join(', ')
                    : 'Vehicle assignment being reviewed'
                }}</small
              >
            </article>
            <p v-if="!data.data.value.transport.length" class="form-help">
              No current or upcoming school transport assignment.
            </p>
          </section>
          <section class="section-panel profile-section">
            <h2>Learning progress</h2>
            <div v-for="course in data.data.value.courses" :key="course.name" class="portal-course">
              <strong>{{ course.title }}</strong>
              <div class="progress-track"><span :style="{ width: `${course.progress}%` }" /></div>
              <small>{{ course.progress }}% complete</small>
            </div>
            <p v-if="!data.data.value.courses.length" class="form-help">
              No published courses assigned yet.
            </p>
          </section>
          <section class="section-panel profile-section">
            <h2>Attendance · {{ data.data.value.attendance_period }}</h2>
            <div
              v-for="day in data.data.value.attendance"
              :key="day.school_date"
              class="record-line"
            >
              <span>{{ day.school_date }}</span
              ><span
                :class="['badge', day.attendance.startsWith('Absent') ? 'pending' : 'success']"
                >{{ day.attendance }}</span
              >
            </div>
            <p v-if="!data.data.value.attendance.length" class="form-help">
              The school has not submitted a register for this student this month.
            </p>
          </section>
        </div>
        <section class="section-panel profile-section">
          <h2>The coming week</h2>
          <div
            v-for="(lesson, index) in data.data.value.timetable"
            :key="index"
            class="followup-row"
          >
            <div>
              <strong>{{ lesson.course.split(' · ')[0] }}</strong
              ><small
                >{{ lesson.school_date }} · {{ lesson.starts_at.slice(0, 5) }}–{{
                  lesson.ends_at.slice(0, 5)
                }}
                · {{ lesson.room.split(' · ')[0] }}</small
              >
            </div>
            <span class="badge">{{ lesson.state }}</span>
          </div>
          <p v-if="!data.data.value.timetable.length" class="form-help">
            No lessons scheduled in the next seven days.
          </p>
        </section>
        <section class="section-panel profile-section">
          <h2>Homework & feedback</h2>
          <div v-for="task in data.data.value.homework" :key="task.name" class="followup-row">
            <div>
              <RouterLink
                v-if="data.data.value.can_learn"
                class="text-link"
                :to="`/homework/${task.name}`"
                >{{ task.title }}</RouterLink
              ><strong v-else>{{ task.title }}</strong
              ><small>Due {{ task.due_at.slice(0, 16) }}</small>
            </div>
            <span class="badge"
              >{{ task.submission?.state || 'To submit'
              }}{{
                task.submission?.state === 'Graded'
                  ? ` · ${task.submission.score}/${task.submission.max_score}`
                  : ''
              }}</span
            >
          </div>
          <p v-if="!data.data.value.homework.length" class="form-help">
            No published homework for this student yet.
          </p>
        </section>
        <h2 class="subsection-heading">Fees and receipts</h2>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Fee reference</th>
                <th>Due</th>
                <th class="numeric">Charged</th>
                <th class="numeric">Still due</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="invoice in data.data.value.invoices" :key="invoice.name">
                <td>{{ invoice.name }}</td>
                <td>{{ invoice.due_date }}</td>
                <td class="numeric">{{ money(invoice.grand_total) }}</td>
                <td class="numeric">{{ money(invoice.outstanding_amount) }}</td>
                <td>{{ invoice.status }}</td>
              </tr>
              <tr v-if="!data.data.value.invoices.length">
                <td colspan="5" class="table-empty">No posted fees for this student.</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-for="receipt in data.data.value.receipts" :key="receipt.name" class="followup-row">
          <div>
            <strong>Payment received · {{ receipt.name }}</strong
            ><small>{{ receipt.posting_date }}</small>
          </div>
          <strong>{{ money(receipt.paid_amount) }}</strong>
        </div>
        <section v-if="data.data.value.results_enabled" class="section-panel profile-section">
          <h2>Released results</h2>
          <ReleasedResult v-for="card in data.data.value.results" :key="card.name" :card="card" />
          <p v-if="!data.data.value.results.length" class="form-help">
            Your school has not released results for this student yet.
          </p>
        </section>
        <p v-if="!data.data.value.results_enabled" class="form-help">
          Report cards are not enabled for this school yet.
        </p>
        <p v-if="!data.data.value.assignments_enabled" class="form-help">
          Homework submissions are not enabled for this school yet.
        </p></template
      ></RequestState
    ></RequestState
  >
</template>

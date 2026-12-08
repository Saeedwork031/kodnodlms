<script setup lang="ts">
import { onMounted } from 'vue';
import { RouterLink } from 'vue-router';
import { ArrowUpRight, Check, Clock3, UsersRound } from 'lucide-vue-next';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { schoolToday } from '@/shared/formatters';
import type { Overview } from '@/shared/contracts';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
const session = useSession();
const overview = useResource<Overview>();
async function load() {
  await overview.load('school.overview', {
    campus: session.selected,
    school_date: schoolToday(session.campus?.timezone),
  });
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="A good day starts here."
    :description="`${session.campus?.campus_name} · A clear view of your school today.`"
    ><RouterLink to="/attendance" class="button primary"
      >Take attendance<ArrowUpRight :size="17" /></RouterLink></PageHeading
  ><RequestState :loading="overview.loading.value" :error="overview.error.value" @retry="load"
    ><template v-if="overview.data.value"
      ><div class="overview-metrics">
        <div>
          <span class="metric-label"><UsersRound :size="17" />Students enrolled</span
          ><strong>{{ overview.data.value.student_count }}</strong
          ><small>Across {{ overview.data.value.classes.length }} active classes</small>
        </div>
        <div>
          <span class="metric-label"><Check :size="17" />Present today</span
          ><strong>{{ overview.data.value.attendance?.present ?? '—' }}</strong
          ><small>{{
            overview.data.value.attendance
              ? `${overview.data.value.attendance.absent} absent · ${overview.data.value.marked} registers saved`
              : 'Attendance not marked'
          }}</small>
        </div>
        <div>
          <span class="metric-label"><Clock3 :size="17" />Registers still due</span
          ><strong>{{ overview.data.value.due }}</strong
          ><small>{{
            overview.data.value.due
              ? 'A little follow-up goes a long way'
              : 'All active classes are up to date'
          }}</small>
        </div>
      </div>
      <section class="section-panel">
        <header class="section-title">
          <div>
            <p class="eyebrow">TODAY’S SCHOOL DAY</p>
            <h2>Your class registers</h2>
          </div>
          <span class="muted">{{ overview.data.value.school_date }}</span>
        </header>
        <div v-if="!overview.data.value.classes.length" class="request-state">
          <strong>Let’s welcome your first class.</strong>
          <p>Add students to start your school day.</p>
          <RouterLink class="button primary" :to="session.campus?.is_demo ? '/setup' : '/students'"
            >Set up a class</RouterLink
          >
        </div>
        <RouterLink
          v-for="c in overview.data.value.classes"
          :key="c.name"
          :to="{ path: '/attendance', query: { class: c.name } }"
          class="class-summary-row"
          ><span class="class-icon">{{ c.class_name.match(/\d+/)?.[0] || 'C' }}</span>
          <div>
            <strong>{{ c.class_name }}</strong
            ><small>{{ c.student_count }} students</small>
          </div>
          <span v-if="c.totals" class="attendance-summary"
            >{{ c.totals.present }} present · {{ c.totals.absent }} absent</span
          ><span v-else class="muted">Attendance not marked</span
          ><span :class="['badge', c.state === 'Submitted' ? 'success' : 'pending']">{{
            c.state === 'Submitted' ? 'Saved' : 'Due today'
          }}</span
          ><ArrowUpRight :size="17"
        /></RouterLink>
      </section>
      <p class="form-help">
        Only submitted daily registers are included. Period and exam attendance stay separate.
      </p></template
    ></RequestState
  >
</template>

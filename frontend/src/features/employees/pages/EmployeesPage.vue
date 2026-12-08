<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import EmployeeForm from '../components/EmployeeForm.vue';
import PolicyForm from '../components/PolicyForm.vue';
import type { EmployeeWorkspace } from '../types';
const session = useSession(),
  data = useResource<EmployeeWorkspace>(),
  adding = ref(false),
  policy = ref(false);
const canApprove = computed(() =>
  session.campus?.roles.some((r) => ['Owner', 'Principal'].includes(r)),
);
async function load() {
  await data.load('employees.workspace', { campus: session.selected });
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="The people behind each day."
    description="Employment records, effective contracts and approved school policies."
    ><button class="button primary" @click="adding = true">Add employee</button></PageHeading
  >
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value">
      <EmployeeForm v-if="adding" :workspace="data.data.value" @cancel="adding = false" />
      <div class="form-actions">
        <RouterLink class="button secondary" to="/staff-attendance">Staff attendance</RouterLink
        ><RouterLink class="button secondary" to="/leave">Time off</RouterLink
        ><button v-if="canApprove" class="button quiet" @click="policy = !policy">
          {{ policy ? 'Close policy form' : 'New staff policy' }}
        </button>
      </div>
      <section v-if="policy" class="section-panel commerce-form">
        <h2>Approve a staff policy</h2>
        <PolicyForm
          @saved="
            policy = false;
            load();
          "
        />
      </section>
      <section class="section-panel commerce-form">
        <div class="section-title-row">
          <h2>Staff policy</h2>
          <span class="eyebrow">{{ data.data.value.policies.length }} approved versions</span>
        </div>
        <p v-if="!data.data.value.policies.length">
          A school owner or principal must approve the working hours, leave year and payroll rules
          before attendance or leave can be used.
        </p>
        <article v-for="p in data.data.value.policies.slice(0, 2)" :key="p.name">
          <strong>{{ p.title }}</strong>
          <p class="form-help">
            From {{ p.effective_from }} · {{ p.daily_hours }} hours/day ·
            {{ p.annual_paid_days }} paid leave days ·
            {{ p.leave_year_start_month === 1 ? 'Jan–Dec' : 'Mar–Feb' }} · {{ p.proration }}
          </p>
        </article>
      </section>
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Employee</th>
              <th>Joined</th>
              <th>Manager</th>
              <th>Employment</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="e in data.data.value.employees" :key="e.employee">
              <td>
                <RouterLink :to="'/employees/' + e.employee"
                  ><strong>{{ e.employee_name }}</strong></RouterLink
                ><small class="block-note">{{ e.employee_number }}</small>
              </td>
              <td>{{ e.date_of_joining }}</td>
              <td>{{ e.manager }}</td>
              <td>{{ e.exit_date ? 'Ends ' + e.exit_date : 'Active' }}</td>
            </tr>
            <tr v-if="!data.data.value.employees.length">
              <td colspan="4" class="table-empty">
                Add your first employee to prepare contracts and attendance.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template></RequestState
  >
</template>

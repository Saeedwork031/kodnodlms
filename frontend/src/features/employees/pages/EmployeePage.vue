<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue';
import { RouterLink, useRoute } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { useCommand } from '@/shared/api/useCommand';
import { money as currency } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import { PrivateDocuments } from '@/features/documents';
import type { Contract, EmployeeDetail } from '../types';
const session = useSession(),
  route = useRoute(),
  data = useResource<EmployeeDetail>(),
  command = useCommand();
const adding = ref(false),
  reason = ref(''),
  exitDate = ref(''),
  exitReason = ref('');
const canApprove = computed(() =>
  session.campus?.roles.some((r) => ['Owner', 'Principal'].includes(r)),
);
const form = reactive({
  kind: 'Initial',
  effective_from: '',
  effective_to: '',
  basic_salary: '',
  probation_until: '',
  terms: '',
});
async function load() {
  await data.load('employees.detail', {
    campus: session.selected,
    employee: route.params.employee,
  });
}
async function propose() {
  if (
    await command.send('employees.contract', {
      campus: session.selected,
      employee: route.params.employee,
      ...form,
      effective_to: form.effective_to || null,
      probation_until: form.probation_until || null,
    })
  ) {
    adding.value = false;
    session.dirty = false;
    await load();
  }
}
async function review(c: Contract, action: string) {
  if (
    await command.send('employees.review', {
      campus: session.selected,
      contract: c.name,
      expected_revision: c.revision,
      action,
      reason: reason.value,
    })
  ) {
    reason.value = '';
    await load();
  }
}
async function exitEmployee() {
  if (
    await command.send('employees.exit_employee', {
      campus: session.selected,
      employee: route.params.employee,
      expected_revision: data.data.value?.employee.revision,
      exit_date: exitDate.value,
      reason: exitReason.value,
    })
  ) {
    session.dirty = false;
    await load();
  }
}
onMounted(load);
</script>
<template>
  <RouterLink to="/employees" class="back-link">← Employees</RouterLink>
  <PageHeading
    :title="data.data.value?.employee.employee_name || 'Employee record'"
    description="Contract changes take effect only after independent approval."
    ><button class="button primary" @click="adding = true">
      Propose contract change
    </button></PageHeading
  >
  <NoticeBanner :message="command.error.value" kind="error" />
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value">
      <PrivateDocuments kind="Employee" :record="String(route.params.employee)" />
      <section class="section-panel commerce-form">
        <h2>Employment details</h2>
        <p>
          {{ data.data.value.employee.employee_number }} · Joined
          {{ data.data.value.employee.date_of_joining }}
        </p>
        <p>Manager: {{ data.data.value.employee.manager }}</p>
        <p v-if="data.data.value.employee.exit_date">
          Employment ends {{ data.data.value.employee.exit_date }} ·
          {{ data.data.value.employee.exit_reason }}
        </p>
      </section>
      <form
        v-if="adding"
        class="section-panel commerce-form homework-form"
        @submit.prevent="propose"
        @input="session.dirty = true"
      >
        <div class="section-title-row">
          <h2>Propose a contract</h2>
          <button type="button" class="button quiet" @click="adding = false">Close</button>
        </div>
        <div class="form-grid">
          <label
            >Change type<select v-model="form.kind">
              <option>Initial</option>
              <option>Confirmation</option>
              <option>Revision</option>
            </select></label
          ><label
            >Monthly basic salary · PKR<input
              v-model="form.basic_salary"
              type="number"
              min="0.01"
              step="0.01"
              required
          /></label>
        </div>
        <div class="form-grid">
          <label>Effective from<input v-model="form.effective_from" type="date" required /></label
          ><label
            >Effective until (optional)<input v-model="form.effective_to" type="date"
          /></label>
        </div>
        <label>Probation ends (optional)<input v-model="form.probation_until" type="date" /></label
        ><label
          >Contract terms<textarea
            v-model="form.terms"
            required
            minlength="5"
            maxlength="1000"
          /></label
        ><button class="button primary" :disabled="command.busy.value">Send for approval</button>
      </form>
      <section class="section-panel commerce-form homework-form">
        <h2>Contract history</h2>
        <label v-if="canApprove"
          >Review reason<input
            v-model="reason"
            minlength="5"
            maxlength="500"
            placeholder="Explain your approval or rejection"
        /></label>
        <p v-if="!data.data.value.contracts.length">No contract has been proposed yet.</p>
        <article v-for="c in data.data.value.contracts" :key="c.name" class="contract-entry">
          <div class="section-title-row">
            <h3>{{ c.kind }} · {{ c.state }}</h3>
            <strong>{{ currency(c.basic_salary) }}/month</strong>
          </div>
          <p>
            From {{ c.effective_from }}{{ c.effective_to ? ' until ' + c.effective_to : ''
            }}<span v-if="c.probation_until"> · Probation ends {{ c.probation_until }}</span>
          </p>
          <p>{{ c.terms }}</p>
          <small class="block-note"
            >Proposed by {{ c.proposed_by
            }}<span v-if="c.approved_by"> · Reviewed by {{ c.approved_by }}</span></small
          >
          <div
            v-if="
              canApprove &&
              c.state === 'Pending' &&
              c.proposed_by !== session.state.user &&
              data.data.value.employee.user !== session.state.user
            "
            class="form-actions"
          >
            <button
              class="button primary"
              :disabled="command.busy.value || reason.length < 5"
              @click="review(c, 'Approve')"
            >
              Approve contract</button
            ><button
              class="button secondary"
              :disabled="command.busy.value || reason.length < 5"
              @click="review(c, 'Reject')"
            >
              Reject
            </button>
          </div>
        </article>
      </section>
      <details
        v-if="canApprove && !data.data.value.employee.exit_date"
        class="section-panel commerce-form"
      >
        <summary>End employment</summary>
        <form class="homework-form" @submit.prevent="exitEmployee">
          <label>Last working date<input v-model="exitDate" type="date" required /></label
          ><label>Reason<textarea v-model="exitReason" minlength="5" required /></label>
          <p class="form-help">
            Work access ends after the last working date. Historical contracts, attendance and
            payroll remain available to authorized staff.
          </p>
          <button class="button secondary" :disabled="command.busy.value">
            Confirm employment exit
          </button>
        </form>
      </details>
    </template></RequestState
  >
</template>

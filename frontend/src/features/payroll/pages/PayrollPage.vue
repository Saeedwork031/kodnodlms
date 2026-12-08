<script setup lang="ts">
import { computed, onMounted } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import PayrollSetup from '../components/PayrollSetup.vue';
import PreparePayroll from '../components/PreparePayroll.vue';
import PayrollRequests from '../components/PayrollRequests.vue';
import type { PayrollWorkspace } from '../types';
const session = useSession(),
  data = useResource<PayrollWorkspace>();
const canConfigure = computed(() =>
  session.campus?.roles.some((r) => ['Owner', 'Principal'].includes(r)),
);
async function load() {
  await data.load('payroll.workspace', { campus: session.selected });
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Pay, with every detail accounted for."
    description="Review earned salaries, deductions and approvals before disbursement."
    ><RouterLink class="button secondary" to="/staff-attendance"
      >Staff attendance</RouterLink
    ></PageHeading
  >
  <RequestState
    :loading="data.loading.value && !data.data.value"
    :error="data.error.value"
    @retry="load"
    ><template v-if="data.data.value">
      <PayrollSetup
        v-if="!data.data.value.settings && canConfigure"
        :workspace="data.data.value"
        @saved="load"
      />
      <p v-else-if="!data.data.value.settings" class="section-panel commerce-form homework-form">
        An owner or principal must configure payroll accounts and approve the withholding policy.
      </p>
      <template v-else>
        <section class="section-panel commerce-form homework-form">
          <h2>Approved payroll policy</h2>
          <p>{{ data.data.value.settings?.policy_reference }}</p>
          <p class="form-help">
            {{ data.data.value.settings?.tax_mode }} · First deposit:
            {{ data.data.value.settings?.deposit_timing.toLowerCase() }}
          </p>
        </section>
        <PreparePayroll :workspace="data.data.value" />
        <section class="section-panel commerce-form homework-form">
          <h2>Monthly payroll</h2>
          <div class="data-table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Month</th>
                  <th>State</th>
                  <th>Prepared by</th>
                  <th>Approved by</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="r in data.data.value.runs" :key="r.name">
                  <td>
                    <RouterLink :to="'/payroll/' + r.name"
                      ><strong>{{ r.period }} · version {{ r.version }}</strong></RouterLink
                    >
                  </td>
                  <td>{{ r.state }}</td>
                  <td>{{ r.prepared_by }}</td>
                  <td>{{ r.approved_by || 'Awaiting review' }}</td>
                </tr>
                <tr v-if="!data.data.value.runs.length">
                  <td colspan="4" class="table-empty">Prepare a finalized staff month to begin.</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
        <section class="section-panel commerce-form homework-form">
          <h2>Employee balances</h2>
          <div class="data-table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Employee</th>
                  <th>Deposit held</th>
                  <th>Advance to recover</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="e in data.data.value.employees" :key="e.employee">
                  <td>{{ e.employee_name }}</td>
                  <td>{{ money(e.deposit_balance || 0) }}</td>
                  <td>{{ money(e.advance_balance || 0) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p class="form-help">
            Balances come from posted company ledgers. Reversed entries are excluded.
          </p>
        </section>
        <PayrollRequests :workspace="data.data.value" @saved="load" />
      </template> </template
  ></RequestState>
</template>

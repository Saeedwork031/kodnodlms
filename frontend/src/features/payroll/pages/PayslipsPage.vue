<script setup lang="ts">
import { onMounted } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import type { PayrollRow } from '../types';
const session = useSession(),
  data = useResource<{
    rows: (PayrollRow & { run: string; period: string; state: string; salary_slip: string })[];
  }>();
async function load() {
  await data.load('payroll.payslips', { campus: session.selected });
}
function print() {
  window.print();
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Your payslips."
    description="Approved salary records, deductions and payment status."
    ><button class="button secondary" @click="print">Print payslips</button></PageHeading
  >
  <RequestState :loading="data.loading.value" :error="data.error.value" @retry="load"
    ><template v-if="data.data.value">
      <p v-if="!data.data.value.rows.length" class="section-panel commerce-form">
        No approved payslips are available yet.
      </p>
      <section
        v-for="r in data.data.value.rows"
        :key="r.run"
        class="section-panel commerce-form homework-form"
      >
        <div class="section-title-row">
          <h2>{{ r.period }} · {{ r.employee_name }}</h2>
          <span class="eyebrow">{{ r.state }}</span>
        </div>
        <p>{{ r.salary_slip }} · {{ r.payment_days }} / {{ r.total_working_days }} paid days</p>
        <div class="data-table-wrap">
          <table class="data-table">
            <tbody>
              <tr>
                <th>Earned basic</th>
                <td>{{ money(r.earned_basic) }}</td>
              </tr>
              <tr v-for="(amount, label) in r.amounts" :key="label">
                <th>{{ label.replaceAll('_', ' ') }}</th>
                <td>{{ money(amount) }}</td>
              </tr>
              <tr>
                <th>Gross pay</th>
                <td>{{ money(r.gross) }}</td>
              </tr>
              <tr>
                <th>Total deductions</th>
                <td>{{ money(r.deductions) }}</td>
              </tr>
              <tr>
                <th>Net pay</th>
                <td>
                  <strong>{{ money(r.net) }}</strong>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template></RequestState
  >
</template>

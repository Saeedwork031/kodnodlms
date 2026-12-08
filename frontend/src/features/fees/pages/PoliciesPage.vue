<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import { useSession } from '@/shared/auth/session';
import { useResource } from '@/shared/api/resource';
import { command, newKey } from '@/shared/api/client';
import { schoolToday, money } from '@/shared/formatters';
import PageHeading from '@/shared/ui/PageHeading.vue';
import RequestState from '@/shared/ui/RequestState.vue';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
import PolicyForm from '../components/PolicyForm.vue';
import PlanForm from '../components/PlanForm.vue';
import type { BillingJob, BillingPreview, FinanceWorkspace, Policies } from '../types';
const session = useSession();
const policies = useResource<Policies>();
const finance = useResource<FinanceWorkspace>();
const preview = useResource<BillingPreview>();
const job = useResource<BillingJob>();
const mode = ref('');
const busy = ref(false);
const error = ref('');
const success = ref('');
const period = ref(schoolToday().slice(0, 7));
let batchKey = newKey();
const formKeys = { policy: newKey(), plan: newKey() };
async function load() {
  await Promise.all([
    policies.load('fees.policies', { campus: session.selected }),
    finance.load('fees.workspace', { campus: session.selected }),
  ]);
}
async function save(kind: 'policy' | 'plan', values: Record<string, unknown>) {
  busy.value = true;
  error.value = '';
  try {
    await command(`fees.${kind}`, {
      ...values,
      campus: session.selected,
      idempotency_key: formKeys[kind],
    });
    success.value =
      kind === 'policy'
        ? 'Class fee rules approved. Posted history is preserved.'
        : 'Student fee plan approved.';
    mode.value = '';
    formKeys[kind] = newKey();
    preview.reset();
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Could not save.';
  } finally {
    busy.value = false;
  }
}
async function review() {
  await preview.load('fees.preview', { campus: session.selected, period: period.value });
  batchKey = newKey();
}
async function inspect(name: string) {
  await job.load('fees.billing_job', { campus: session.selected, name });
  await load();
}
async function post() {
  if (!preview.data.value) return;
  busy.value = true;
  error.value = '';
  try {
    const result = await command<{ job: string; state: string }>('fees.post_batch', {
      campus: session.selected,
      period: preview.data.value.period,
      preview_fingerprint: preview.data.value.fingerprint,
      idempotency_key: batchKey,
    });
    success.value = 'Billing queued. Its saved status remains available after reload.';
    preview.reset();
    await inspect(result.job);
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'The billing request was not confirmed.';
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>
<template>
  <PageHeading
    title="Thoughtful fees. Predictable billing."
    description="Approve dated rules, review concessions, and reconcile every posted charge."
    ><RouterLink class="button secondary" to="/fees">Back to fees</RouterLink></PageHeading
  >
  <NoticeBanner :message="success" kind="success" /><NoticeBanner :message="error" kind="error" />
  <RequestState
    :loading="policies.loading.value || finance.loading.value"
    :error="policies.error.value || finance.error.value"
    @retry="load"
  >
    <div class="list-toolbar">
      <h2>Approved policies</h2>
      <div
        v-if="session.campus?.roles.some((r) => ['Owner', 'Principal'].includes(r))"
        class="footer-actions"
      >
        <button class="button secondary" @click="mode = mode === 'plan' ? '' : 'plan'">
          Assign a student plan</button
        ><button class="button primary" @click="mode = mode === 'policy' ? '' : 'policy'">
          New policy version
        </button>
      </div>
    </div>
    <PolicyForm
      v-if="mode === 'policy' && policies.data.value"
      :options="policies.data.value"
      :busy="busy"
      @save="save('policy', $event)"
    />
    <PlanForm
      v-if="mode === 'plan' && policies.data.value"
      :options="policies.data.value"
      :students="finance.data.value?.students || []"
      :busy="busy"
      @save="save('plan', $event)"
    />
    <div class="data-table-wrap">
      <table class="data-table">
        <thead>
          <tr>
            <th>Policy</th>
            <th>Version</th>
            <th>Effective dates</th>
            <th>Calendar / partial month</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in policies.data.value?.policies" :key="p.name">
            <td>
              <strong>{{ p.title }}</strong
              ><small>{{ p.name }}</small>
            </td>
            <td>{{ p.version }}</td>
            <td>{{ p.effective_from }} → {{ p.effective_to || 'Open ended' }}</td>
            <td>{{ p.billing_calendar }} / {{ p.proration }}</td>
          </tr>
          <tr v-if="!policies.data.value?.policies.length">
            <td colspan="4" class="table-empty">Create the first approved class fee policy.</td>
          </tr>
        </tbody>
      </table>
    </div>
    <details class="billing-section">
      <summary>{{ policies.data.value?.plans.length || 0 }} saved student plans</summary>
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Student</th>
              <th>Concession</th>
              <th>Effective dates</th>
              <th>Reason</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in policies.data.value?.plans" :key="p.name">
              <td>
                {{
                  finance.data.value?.students.find((s) => s.name === p.student)?.student_name ||
                  p.student
                }}
              </td>
              <td>
                {{ p.discount_kind
                }}<template v-if="p.discount_kind === 'Manual'">
                  · {{ p.discount_percent }}%</template
                >
              </td>
              <td>{{ p.effective_from }} → {{ p.effective_to || 'Open ended' }}</td>
              <td>{{ p.discount_reason || 'Standard plan' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </details>
    <section class="billing-section">
      <h2>Monthly billing</h2>
      <form class="billing-controls" @submit.prevent="review">
        <label
          >Billing month<input
            v-model="period"
            type="month"
            required
            @change="preview.reset()" /></label
        ><button class="button secondary" :disabled="preview.loading.value">
          {{ preview.loading.value ? 'Preparing preview…' : 'Preview charges' }}
        </button>
      </form>
      <NoticeBanner :message="preview.error.value" kind="error" />
      <template v-if="preview.data.value"
        ><NoticeBanner
          v-if="preview.data.value.exceptions.length"
          :message="`${preview.data.value.exceptions.length} exceptions need review before posting.`"
          kind="error"
        />
        <ul v-if="preview.data.value.exceptions.length" class="exception-list">
          <li v-for="(e, index) in preview.data.value.exceptions" :key="index">
            {{ e.student }}: {{ e.reason }}
          </li>
        </ul>
        <p v-if="!preview.data.value.can_post" class="form-help">
          Future preview — posting becomes available on the invoice date.
        </p>
        <div class="data-table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Student</th>
                <th>Charge calculation</th>
                <th>Invoice / due date</th>
                <th class="numeric">Amount</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(r, index) in preview.data.value.rows" :key="index">
                <td>
                  <strong>{{ r.student_name }}</strong
                  ><small>{{ r.student }}</small>
                </td>
                <td>
                  <div v-for="l in r.lines" :key="l.label">
                    {{ l.label }} · {{ money(l.gross) }} − {{ money(l.discount) }} =
                    {{ money(l.net)
                    }}<small
                      >{{ l.waived ? 'Approved waiver' : l.category }} · {{ l.eligible_days }}/{{
                        l.month_days
                      }}
                      days · {{ l.proration }}</small
                    >
                  </div>
                </td>
                <td>{{ r.posting_date }} / {{ r.due_date }}</td>
                <td class="numeric">{{ money(r.total) }}</td>
              </tr>
              <tr
                v-for="r in preview.data.value.transport?.rows || []"
                :key="`transport-${r.student}`"
              >
                <td>{{ r.student_name }}</td>
                <td>
                  School transport<small v-for="(s, index) in r.sources" :key="index"
                    >{{ s.route_title }} · {{ s.stop_title }} · {{ money(s.amount) }}</small
                  >
                </td>
                <td>Approved transport calendar</td>
                <td class="numeric">{{ money(r.total) }}</td>
              </tr>
              <tr
                v-if="!preview.data.value.rows.length && !preview.data.value.transport?.rows.length"
              >
                <td colspan="4" class="table-empty">No unbilled charges.</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="footer-actions">
          <strong>Batch total · {{ money(preview.data.value.total) }}</strong
          ><button
            class="button primary"
            :disabled="
              busy ||
              !preview.data.value.can_post ||
              preview.data.value.exceptions.length > 0 ||
              (!preview.data.value.rows.length && !preview.data.value.transport?.rows.length)
            "
            @click="post"
          >
            {{ busy ? 'Queueing…' : 'Post reviewed batch' }}
          </button>
        </div>
      </template>
    </section>
    <section class="billing-section">
      <h2>Saved billing jobs</h2>
      <p class="form-help">
        Refresh a queued job to see worker completion. A failed job needs a fresh preview before
        another request.
      </p>
      <NoticeBanner :message="job.error.value || job.data.value?.last_error || ''" kind="error" />
      <p v-if="job.data.value">
        {{ job.data.value.period }} · {{ job.data.value.state
        }}<template v-if="job.data.value.result">
          · {{ job.data.value.result.invoices.length }} invoices ·
          {{ money(job.data.value.result.total) }} · {{ job.data.value.result.waived }} waived
          lines</template
        >
      </p>
      <div class="data-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th>Month</th>
              <th>Status</th>
              <th>Review</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="j in policies.data.value?.jobs" :key="j.name">
              <td>{{ j.period }}</td>
              <td>{{ j.state }}</td>
              <td>
                <button class="text-link" :disabled="job.loading.value" @click="inspect(j.name)">
                  Refresh status
                </button>
              </td>
            </tr>
            <tr v-if="!policies.data.value?.jobs.length">
              <td colspan="3" class="table-empty">No billing jobs yet.</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </RequestState>
</template>

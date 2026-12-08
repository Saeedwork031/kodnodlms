<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { useSession } from '@/shared/auth/session';
import { useCommand } from '@/shared/api/useCommand';
import { useResource } from '@/shared/api/resource';
import { money, schoolToday } from '@/shared/formatters';
import NoticeBanner from '@/shared/ui/NoticeBanner.vue';
interface Preview {
  fingerprint: string;
  effective_date: string;
  invoices: { name: string; grand_total: number; outstanding_amount: number; docstatus: number }[];
  retained_attendance: { name: string; school_date: string }[];
  report_cards: string[];
  riders: { name: string }[];
}
interface Review {
  name: string;
  state: string;
  revision: number;
  requested_by: string;
  reviewed_by: string | null;
  effective_date: string;
  reason: string;
  review_reason: string | null;
  snapshot: Preview;
}
const props = defineProps<{ student: string; hasOpenEnrollment: boolean }>();
const emit = defineEmits<{ saved: [] }>();
const session = useSession(),
  command = useCommand(),
  preview = useResource<Preview>(),
  history = useResource<Review[]>();
const day = ref(''),
  reason = ref(''),
  decisionReason = ref(''),
  retain = ref(false),
  success = ref('');
async function load() {
  await history.load('students.exit_history', { campus: session.selected, student: props.student });
}
async function inspect() {
  retain.value = false;
  await preview.load('students.exit_preview', {
    campus: session.selected,
    student: props.student,
    effective_date: day.value,
  });
}
async function request() {
  if (!preview.data.value || !retain.value) return;
  const result = await command.send('students.request_exit', {
    campus: session.selected,
    student: props.student,
    effective_date: preview.data.value.effective_date,
    preview_fingerprint: preview.data.value.fingerprint,
    retain_posted_dues: true,
    reason: reason.value,
  });
  if (result) {
    session.dirty = false;
    preview.reset();
    success.value = 'Historical exit requested. A different owner or principal must review it.';
    await load();
  }
}
async function review(row: Review, action: 'Approve' | 'Reject') {
  if (!retain.value) return;
  const result = await command.send('students.review_exit', {
    campus: session.selected,
    request: row.name,
    expected_revision: row.revision,
    action,
    retain_posted_dues: true,
    reason: decisionReason.value,
  });
  if (result) {
    session.dirty = false;
    success.value = `Exit adjustment ${
      action === 'Approve' ? 'approved' : 'rejected'
    }. Posted records are retained.`;
    await load();
    emit('saved');
  }
}
onMounted(load);
</script>
<template>
  <section class="section-panel profile-section">
    <h2>Historical exit adjustment</h2>
    <p class="form-help">
      Use this for a departure recorded after its actual date. Two different owners or principals
      review the records and explicitly retain posted dues. Arrange any financial cancellation or
      refund through Fees or Accounting before preparing the final preview. Recorded attendance,
      released results, invoices and receipts stay in history.
    </p>
    <NoticeBanner
      :message="command.error.value || preview.error.value || history.error.value"
      kind="error"
    /><NoticeBanner :message="success" kind="success" />
    <form
      v-if="hasOpenEnrollment && !history.data.value?.some((r) => r.state === 'Pending')"
      class="form-grid two"
      @submit.prevent="inspect"
    >
      <label
        >Actual exit date<input
          v-model="day"
          type="date"
          :max="schoolToday()"
          required
          @change="preview.reset()"
      /></label>
      <div class="form-actions">
        <button class="button secondary" :disabled="preview.loading.value">
          Review exit impact
        </button>
      </div>
    </form>
    <div v-if="preview.data.value">
      <p>
        {{ preview.data.value.invoices.length }} posted or cancelled invoices ·
        {{ preview.data.value.retained_attendance.length }} later attendance registers retained ·
        {{ preview.data.value.report_cards.length }} released report snapshots retained ·
        {{ preview.data.value.riders.length }} transport assignments ended or cancelled.
      </p>
      <div v-for="invoice in preview.data.value.invoices" :key="invoice.name" class="followup-row">
        <span>{{ invoice.name }} · {{ invoice.docstatus === 2 ? 'Cancelled' : 'Posted' }}</span
        ><strong>{{ money(invoice.outstanding_amount) }} due retained</strong>
      </div>
      <label
        >Historical exit reason<textarea v-model="reason" minlength="10" maxlength="500" required />
      </label>
      <label
        ><input v-model="retain" type="checkbox" />I have reviewed the records and request that
        posted dues remain collectible.</label
      >
      <button
        class="button primary"
        :disabled="command.busy.value || !retain || reason.trim().length < 10"
        @click="request"
      >
        Request historical exit
      </button>
    </div>
    <div v-for="row in history.data.value" :key="row.name" class="profile-section">
      <h3>{{ row.state }} · exit from {{ row.effective_date }}</h3>
      <p>{{ row.reason }}</p>
      <p class="form-help">
        Requested by {{ row.requested_by
        }}<template v-if="row.reviewed_by">
          · reviewed by {{ row.reviewed_by }} · {{ row.review_reason }}</template
        >
      </p>
      <div v-for="invoice in row.snapshot.invoices" :key="invoice.name" class="followup-row">
        <span>{{ invoice.name }}</span
        ><strong>{{ money(invoice.outstanding_amount) }} reviewed due</strong>
      </div>
      <template v-if="row.state === 'Pending' && row.requested_by !== session.state.user">
        <p>
          {{ row.snapshot.retained_attendance.length }} later attendance registers and
          {{ row.snapshot.report_cards.length }} result snapshots retained.
          {{ row.snapshot.riders.length }} transport assignments end at this exit.
        </p>
        <label
          >Exit review reason<textarea
            v-model="decisionReason"
            minlength="10"
            maxlength="500"
            required
          />
        </label>
        <label
          ><input v-model="retain" type="checkbox" />I reviewed the effective date and posted dues;
          approval keeps these dues collectible.</label
        >
        <div class="form-actions">
          <button
            class="button primary"
            :disabled="command.busy.value || !retain || decisionReason.trim().length < 10"
            @click="review(row, 'Approve')"
          >
            Approve historical exit</button
          ><button
            class="button secondary"
            :disabled="command.busy.value || !retain || decisionReason.trim().length < 10"
            @click="review(row, 'Reject')"
          >
            Reject exit request
          </button>
        </div>
      </template>
      <p v-else-if="row.state === 'Pending'" class="form-help">
        Waiting for a different owner or principal.
      </p>
    </div>
  </section>
</template>
